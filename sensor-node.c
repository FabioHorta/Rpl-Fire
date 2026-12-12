#include "contiki.h"
#include "net/routing/routing.h"
#include "random.h"
#include "net/netstack.h"
#include "net/ipv6/simple-udp.h"
#include "sys/node-id.h"
#include "dev/serial-line.h"
#include "net/ipv6/uip-ds6-route.h"
#include "rpl-fire.h"
#include <stdio.h>
#include <string.h>

/* As linhas "EV ..." sao lidas pelos scripts do Cooja (os .js de sim/scripts, por
   posicao dos campos) e por analise/logs.py: mudar uma e mudar esses. */

#include "sys/log.h"
#define LOG_MODULE "App"
#define LOG_LEVEL LOG_LEVEL_INFO

/* Intervalo entre leituras periodicas */
#define READING_INTERVAL  (30 * CLOCK_SECOND)

/* O sensor mede a cada segundo, mas so envia leituras de 30 em 30 s */
#define SAMPLE_INTERVAL   (CLOCK_SECOND)

/* Tres sensores simulados por no:
   - temperatura, em decimas de grau Celsius;
   - fumo (sensor otico), em % de obscurecimento;
   - humidade relativa, em %.
   O sensor otico de fumo tambem dispara com nevoeiro (as goticulas dispersam
   a luz como o fumo); a temperatura e a humidade distinguem os dois casos. */
#define TEMP_BASE_DC      180   /* 18,0 C */
#define TEMP_NOISE_DC     5
#define TEMP_FOG_DC       (-20) /* o nevoeiro arrefece 2,0 C */
#define SMOKE_NOISE_PCT   2
#define SMOKE_FOG_PCT     40    /* obscurecimento causado pelo nevoeiro */
#define HUM_BASE_PCT      60
#define HUM_FOG_PCT       97
#define HUM_NOISE_PCT     2

/* Efeito do fogo por segundo desde que chegou ao no, com limites */
#define FIRE_RISE_DC_PER_S  20  /* +2,0 C/s ate +60,0 C */
#define FIRE_MAX_RISE_DC    600
#define FIRE_SMOKE_PCT_PER_S 5  /* +5 %/s ate 80 % */
#define FIRE_MAX_SMOKE_PCT   80
#define FIRE_DRY_PCT_PER_S   1  /* -1 %/s ate 15 % */
#define FIRE_MIN_HUM_PCT     15

/* Limiares e regra de fusao:
   alarme = fumo E (temperatura alta OU humidade baixa) */
#define TEMP_THRESHOLD_DC 500   /* 50,0 C */
#define SMOKE_THRESHOLD_PCT 20
#define HUM_THRESHOLD_PCT 35

/* Retransmissao do alarme: comeca em 2 s e duplica ate 16 s */
#define ALARM_RETX_MIN    (2 * CLOCK_SECOND)
#define ALARM_RETX_MAX    (16 * CLOCK_SECOND)

static struct simple_udp_connection udp_conn;

/* Uma medicao dos tres sensores */
struct reading {
  int temp;       /* decimas de grau Celsius */
  int smoke;      /* % de obscurecimento */
  int hum;        /* % de humidade relativa */
};

static uint8_t on_fire;          /* 1 depois de receber "fire" pela porta serie */
static clock_time_t fire_start;  /* instante em que recebeu "fire" */
static uint8_t in_fog;           /* 1 depois de receber "fog" pela porta serie */
static uint8_t smoke_seen;       /* 1 depois de o sensor de fumo passar o limiar */
static uint8_t detected;         /* 1 depois de a fusao confirmar fogo */
static uint8_t reachable;        /* 1 se o no tem rota para a raiz */
static uint16_t parent_id;       /* ID do pai preferido no RPL (0 = nenhum) */

/* Estado do alarme */
static uint8_t alarm_pending;    /* 1 enquanto espera pelo ACK */
static uint8_t alarm_acked;      /* 1 depois de receber o ACK */
static unsigned alarm_seq;       /* numero de sequencia do alarme */
static unsigned alarm_attempts;  /* envios feitos deste alarme */
static struct reading alarm_reading; /* medicao no momento da detecao */
static clock_time_t retx_interval;
static struct etimer alarm_timer;

/*---------------------------------------------------------------------------*/
/* Ruido uniforme em [-max, +max] */
static int
noise(int max)
{
  return (int)(random_rand() % (2 * max + 1)) - max;
}

/* Le os tres sensores simulados: valor de base (com ou sem nevoeiro),
   mais ruido, mais o efeito do fogo se o no estiver a arder */
static void
read_sensors(struct reading *r)
{
  long secs;

  r->temp = TEMP_BASE_DC + (in_fog ? TEMP_FOG_DC : 0) + noise(TEMP_NOISE_DC);
  r->smoke = (in_fog ? SMOKE_FOG_PCT : SMOKE_NOISE_PCT) + noise(SMOKE_NOISE_PCT);
  r->hum = (in_fog ? HUM_FOG_PCT : HUM_BASE_PCT) + noise(HUM_NOISE_PCT);

  if(on_fire) {
    secs = (long)((clock_time() - fire_start) / CLOCK_SECOND);
    r->temp += (int)(secs * FIRE_RISE_DC_PER_S < FIRE_MAX_RISE_DC ?
                     secs * FIRE_RISE_DC_PER_S : FIRE_MAX_RISE_DC);
    r->smoke += (int)(secs * FIRE_SMOKE_PCT_PER_S < FIRE_MAX_SMOKE_PCT ?
                      secs * FIRE_SMOKE_PCT_PER_S : FIRE_MAX_SMOKE_PCT);
    r->hum -= (int)(secs * FIRE_DRY_PCT_PER_S);
    if(r->hum < FIRE_MIN_HUM_PCT) {
      r->hum = FIRE_MIN_HUM_PCT;
    }
  }

  /* Limites fisicos */
  if(r->smoke < 0) {
    r->smoke = 0;
  } else if(r->smoke > 100) {
    r->smoke = 100;
  }
  if(r->hum > 100) {
    r->hum = 100;
  }
}

/* Regra de fusao: o fumo sozinho pode ser nevoeiro; so e fogo se tambem
   houver calor ou ar seco */
static int
fusion_says_fire(const struct reading *r)
{
  return r->smoke >= SMOKE_THRESHOLD_PCT &&
         (r->temp >= TEMP_THRESHOLD_DC || r->hum <= HUM_THRESHOLD_PCT);
}
/*---------------------------------------------------------------------------*/
/* Visualizacao no Cooja: as linhas "#A ..." sao lidas pela interface
   MoteAttributes. "color=" muda a cor do no; os outros atributos aparecem
   escritos por baixo do no. */
static void
show_reading(const struct reading *r)
{
  printf("#A temp=%d.%dC\n", r->temp / 10, r->temp % 10);
  /* Fumo e humidade so nos nos com fogo ou nevoeiro, para nao encher o ecra */
  if(on_fire || in_fog) {
    printf("#A fumo=%d%%\n", r->smoke);
    printf("#A hum=%d%%\n", r->hum);
  }
}

static void
update_color(void)
{
  if(alarm_acked) {
    printf("#A color=red\n");      /* alarme confirmado pela raiz */
  } else if(alarm_pending) {
    printf("#A color=orange\n");   /* alarme enviado, a espera do ACK */
  } else if(in_fog) {
    printf("#A color=gray\n");     /* nevoeiro: fumo sem fogo, sem alarme */
  } else if(reachable) {
    printf("#A color=green\n");    /* normal */
  } else {
    printf("#A color=yellow\n");   /* sem rota para a raiz */
  }
}
/*---------------------------------------------------------------------------*/
/* Pai preferido: o RPL instala-o como rota por omissao. No Cooja o endereco
   de ligacao repete o ID do no, por isso o ID sai dos dois ultimos bytes.
   "#L <id> 1" desenha uma seta deste no para o pai (Mote2MoteRelations). */
static void
check_parent(void)
{
  const uip_ipaddr_t *p = uip_ds6_defrt_choose();
  uint16_t id = p != NULL ? (p->u8[14] << 8) | p->u8[15] : 0;

  if(id != parent_id) {
    if(parent_id != 0) {
      printf("#L %u 0\n", parent_id);
    }
    if(id != 0) {
      printf("#L %u 1\n", id);
    }
    parent_id = id;
    printf("EV PARENT %u\n", id);
  }
}
/*---------------------------------------------------------------------------*/
/* Envia (ou reenvia) o alarme e agenda a proxima tentativa */
static void
send_alarm(void)
{
  static char str[40];
  uip_ipaddr_t dest_ipaddr;

  if(NETSTACK_ROUTING.node_is_reachable() &&
     NETSTACK_ROUTING.get_root_ipaddr(&dest_ipaddr)) {
    snprintf(str, sizeof(str), MSG_MEDICAO_FMT, MSG_ALARME, node_id, alarm_seq,
             alarm_reading.temp, alarm_reading.smoke, alarm_reading.hum);
    simple_udp_sendto(&udp_conn, str, strlen(str), &dest_ipaddr);
    alarm_attempts++;
    printf("EV TXA %u %u\n", alarm_seq, alarm_attempts);
  } else {
    /* Sem rota: nao envia agora, tenta outra vez no proximo intervalo */
    printf("EV NOROUTE %u\n", alarm_seq);
  }

  etimer_set(&alarm_timer, retx_interval);
  retx_interval = retx_interval * 2;
  if(retx_interval > ALARM_RETX_MAX) {
    retx_interval = ALARM_RETX_MAX;
  }
}

/*---------------------------------------------------------------------------*/
PROCESS(udp_client_process, "UDP client");
AUTOSTART_PROCESSES(&udp_client_process);
/*---------------------------------------------------------------------------*/
static void
udp_rx_callback(struct simple_udp_connection *c,
         const uip_ipaddr_t *sender_addr,
         uint16_t sender_port,
         const uip_ipaddr_t *receiver_addr,
         uint16_t receiver_port,
         const uint8_t *data,
         uint16_t datalen)
{
  char buf[16];
  unsigned seq;
  uint16_t n;

  /* Os dados nao terminam em '\0': copiar para um buffer local */
  n = datalen < sizeof(buf) - 1 ? datalen : sizeof(buf) - 1;
  memcpy(buf, data, n);
  buf[n] = '\0';

  /* ACK do alarme */
  if(sscanf(buf, MSG_ACK_FMT, &seq) == 1 && alarm_pending && seq == alarm_seq) {
    alarm_pending = 0;
    alarm_acked = 1;
    etimer_stop(&alarm_timer);
    printf("EV ACK %u %u\n", seq, alarm_attempts);
    update_color();
  }
}
/*---------------------------------------------------------------------------*/
PROCESS_THREAD(udp_client_process, ev, data)
{
  static struct etimer periodic_timer;
  static struct etimer sample_timer;
  static char str[40];
  static unsigned seq;
  uip_ipaddr_t dest_ipaddr;
  struct reading r;

  PROCESS_BEGIN();

  simple_udp_register(&udp_conn, UDP_CLIENT_PORT, NULL,
                      UDP_SERVER_PORT, udp_rx_callback);

  /* Primeiro envio num instante aleatorio, para os sensores nao sincronizarem */
  update_color();
  etimer_set(&periodic_timer, random_rand() % READING_INTERVAL);
  etimer_set(&sample_timer, SAMPLE_INTERVAL);
  while(1) {
    PROCESS_WAIT_EVENT();

    if(ev == serial_line_event_message && data != NULL &&
       strcmp((char *)data, "fire") == 0) {
      /* A frente de fogo chegou a este no (enviado pelo script do Cooja) */
      if(!on_fire) {
        on_fire = 1;
        fire_start = clock_time();
        printf("EV FIRE\n");
      }

    } else if(ev == serial_line_event_message && data != NULL &&
              strcmp((char *)data, "fog") == 0) {
      /* Nevoeiro neste no: o sensor de fumo dispara, mas nao e fogo */
      if(!in_fog) {
        in_fog = 1;
        printf("EV FOG\n");
        update_color();
      }

    } else if(ev == PROCESS_EVENT_TIMER && data == &sample_timer) {
      /* Entrada/saida do DODAG: muda a cor e regista no log */
      if(NETSTACK_ROUTING.node_is_reachable() != reachable) {
        reachable = NETSTACK_ROUTING.node_is_reachable();
        printf("EV REACH %u\n", reachable);
        update_color();
      }
      check_parent();

      /* Medicao local a cada segundo */
      read_sensors(&r);
      if(on_fire || in_fog) {
        show_reading(&r);   /* atualiza o ecra a cada segundo */
      }

      /* Um detetor so de fumo daria alarme aqui (conta os alarmes falsos
         que a fusao evita) */
      if(!smoke_seen && r.smoke >= SMOKE_THRESHOLD_PCT) {
        smoke_seen = 1;
        printf("EV SMOKE %d %d %d\n", r.temp, r.smoke, r.hum);
      }

      /* Fusao dos tres sensores: so aqui se confirma o fogo */
      if(!detected && fusion_says_fire(&r)) {
        detected = 1;
        printf("EV DETECT %d %d %d\n", r.temp, r.smoke, r.hum);
        /* Inicia o alarme: envia ja e retransmite ate receber o ACK */
        alarm_pending = 1;
        alarm_reading = r;
        alarm_attempts = 0;
        retx_interval = ALARM_RETX_MIN;
        update_color();
        send_alarm();
      }
      etimer_reset(&sample_timer);

    } else if(ev == PROCESS_EVENT_TIMER && data == &alarm_timer) {
      /* Passou o intervalo sem ACK: retransmite */
      if(alarm_pending) {
        send_alarm();
      }

    } else if(ev == PROCESS_EVENT_TIMER && data == &periodic_timer) {
      /* So envia depois de o no ter entrado no DODAG */
      if(NETSTACK_ROUTING.node_is_reachable() &&
          NETSTACK_ROUTING.get_root_ipaddr(&dest_ipaddr)) {
        read_sensors(&r);
        snprintf(str, sizeof(str), MSG_MEDICAO_FMT, MSG_LEITURA, node_id, seq,
                 r.temp, r.smoke, r.hum);
        simple_udp_sendto(&udp_conn, str, strlen(str), &dest_ipaddr);
        printf("EV TXD %u %d %d %d\n", seq, r.temp, r.smoke, r.hum);
        show_reading(&r);
        seq++;
      } else {
        LOG_INFO("Not reachable yet\n");
      }

      /* Jitter de +-1 s para evitar colisoes entre sensores */
      etimer_set(&periodic_timer, READING_INTERVAL
        - CLOCK_SECOND + (random_rand() % (2 * CLOCK_SECOND)));
    }
  }

  PROCESS_END();
}
/*---------------------------------------------------------------------------*/
