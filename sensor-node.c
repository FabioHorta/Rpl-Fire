#include "contiki.h"
#include "net/routing/routing.h"
#include "random.h"
#include "net/netstack.h"
#include "net/ipv6/simple-udp.h"
#include "sys/node-id.h"
#include "dev/serial-line.h"
#include "net/ipv6/uip-ds6-route.h"
#include <stdio.h>
#include <string.h>

#include "sys/log.h"
#define LOG_MODULE "App"
#define LOG_LEVEL LOG_LEVEL_INFO

#define UDP_CLIENT_PORT	8765
#define UDP_SERVER_PORT	5678

/* Intervalo entre leituras periodicas */
#define READING_INTERVAL  (30 * CLOCK_SECOND)

/* Temperatura ambiente simulada, em decimas de grau Celsius */
#define TEMP_BASE_DC      180
#define TEMP_NOISE_DC     5

/* O sensor mede a cada segundo, mas so envia leituras de 30 em 30 s */
#define SAMPLE_INTERVAL   (CLOCK_SECOND)

/* Limiar de detecao de fogo: 50,0 C */
#define TEMP_THRESHOLD_DC 500

/* Efeito do fogo: +2,0 C por segundo, ate +60,0 C */
#define FIRE_RISE_DC_PER_S  20
#define FIRE_MAX_RISE_DC    600

/* Retransmissao do alarme: comeca em 2 s e duplica ate 16 s */
#define ALARM_RETX_MIN    (2 * CLOCK_SECOND)
#define ALARM_RETX_MAX    (16 * CLOCK_SECOND)

static struct simple_udp_connection udp_conn;

static uint8_t on_fire;          /* 1 depois de receber "fire" pela porta serie */
static clock_time_t fire_start;  /* instante em que recebeu "fire" */
static uint8_t detected;         /* 1 depois de passar o limiar */
static uint8_t reachable;        /* 1 se o no tem rota para a raiz */
static uint16_t parent_id;       /* ID do pai preferido no RPL (0 = nenhum) */

/* Estado do alarme */
static uint8_t alarm_pending;    /* 1 enquanto espera pelo ACK */
static uint8_t alarm_acked;      /* 1 depois de receber o ACK */
static unsigned alarm_seq;       /* numero de sequencia do alarme */
static unsigned alarm_attempts;  /* envios feitos deste alarme */
static int alarm_temp;           /* temperatura no momento da detecao */
static clock_time_t retx_interval;
static struct etimer alarm_timer;

/*---------------------------------------------------------------------------*/
/* Temperatura simulada: base + ruido uniforme em [-TEMP_NOISE_DC, +TEMP_NOISE_DC],
   mais a subida provocada pelo fogo, se o no estiver a arder */
static int
read_temperature(void)
{
  int temp;
  long rise;

  temp = TEMP_BASE_DC
         + (int)(random_rand() % (2 * TEMP_NOISE_DC + 1)) - TEMP_NOISE_DC;

  if(on_fire) {
    rise = (long)((clock_time() - fire_start) / CLOCK_SECOND) * FIRE_RISE_DC_PER_S;
    if(rise > FIRE_MAX_RISE_DC) {
      rise = FIRE_MAX_RISE_DC;
    }
    temp += (int)rise;
  }
  return temp;
}
/*---------------------------------------------------------------------------*/
/* Visualizacao no Cooja: as linhas "#A ..." sao lidas pela interface
   MoteAttributes. "color=" muda a cor do no; os outros atributos aparecem
   escritos por baixo do no. */
static void
show_temperature(int temp)
{
  printf("#A temp=%d.%dC\n", temp / 10, temp % 10);
}

static void
update_color(void)
{
  if(alarm_acked) {
    printf("#A color=red\n");      /* alarme confirmado pela raiz */
  } else if(alarm_pending) {
    printf("#A color=orange\n");   /* alarme enviado, a espera do ACK */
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
  static char str[32];
  uip_ipaddr_t dest_ipaddr;

  if(NETSTACK_ROUTING.node_is_reachable() &&
     NETSTACK_ROUTING.get_root_ipaddr(&dest_ipaddr)) {
    snprintf(str, sizeof(str), "A %u %u %d", node_id, alarm_seq, alarm_temp);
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

  /* ACK do alarme: "K <seq>" */
  if(sscanf(buf, "K %u", &seq) == 1 && alarm_pending && seq == alarm_seq) {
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
  static char str[32];
  static unsigned seq;
  uip_ipaddr_t dest_ipaddr;
  int temp;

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

    } else if(ev == PROCESS_EVENT_TIMER && data == &sample_timer) {
      /* Entrada/saida do DODAG: muda a cor e regista no log */
      if(NETSTACK_ROUTING.node_is_reachable() != reachable) {
        reachable = NETSTACK_ROUTING.node_is_reachable();
        printf("EV REACH %u\n", reachable);
        update_color();
      }
      check_parent();

      /* Medicao local a cada segundo: deteta a passagem do limiar */
      temp = read_temperature();
      if(on_fire) {
        show_temperature(temp);
      }
      if(!detected && temp >= TEMP_THRESHOLD_DC) {
        detected = 1;
        printf("EV DETECT %d\n", temp);
        /* Inicia o alarme: envia ja e retransmite ate receber o ACK */
        alarm_pending = 1;
        alarm_temp = temp;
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
        temp = read_temperature();
        snprintf(str, sizeof(str), "D %u %u %d", node_id, seq, temp);
        simple_udp_sendto(&udp_conn, str, strlen(str), &dest_ipaddr);
        printf("EV TXD %u %d\n", seq, temp);
        show_temperature(temp);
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
