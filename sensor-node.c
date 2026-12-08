#include "contiki.h"
#include "net/routing/routing.h"
#include "random.h"
#include "net/netstack.h"
#include "net/ipv6/simple-udp.h"
#include "sys/node-id.h"
#include "dev/serial-line.h"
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

static struct simple_udp_connection udp_conn;

static uint8_t on_fire;          /* 1 depois de receber "fire" pela porta serie */
static clock_time_t fire_start;  /* instante em que recebeu "fire" */
static uint8_t detected;         /* 1 depois de passar o limiar */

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
  /* Os ACK dos alarmes ("K <seq>") sao tratados no passo 4c */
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
      /* Medicao local a cada segundo: deteta a passagem do limiar */
      temp = read_temperature();
      if(!detected && temp >= TEMP_THRESHOLD_DC) {
        detected = 1;
        printf("EV DETECT %d\n", temp);
      }
      etimer_reset(&sample_timer);

    } else if(ev == PROCESS_EVENT_TIMER && data == &periodic_timer) {
      /* So envia depois de o no ter entrado no DODAG */
      if(NETSTACK_ROUTING.node_is_reachable() &&
          NETSTACK_ROUTING.get_root_ipaddr(&dest_ipaddr)) {
        temp = read_temperature();
        snprintf(str, sizeof(str), "D %u %u %d", node_id, seq, temp);
        simple_udp_sendto(&udp_conn, str, strlen(str), &dest_ipaddr);
        printf("EV TXD %u %d\n", seq, temp);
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
