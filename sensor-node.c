#include "contiki.h"
#include "net/routing/routing.h"
#include "random.h"
#include "net/netstack.h"
#include "net/ipv6/simple-udp.h"
#include "sys/node-id.h"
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

static struct simple_udp_connection udp_conn;

/*---------------------------------------------------------------------------*/
/* Temperatura simulada: base + ruido uniforme em [-TEMP_NOISE_DC, +TEMP_NOISE_DC] */
static int
read_temperature(void)
{
  return TEMP_BASE_DC
         + (int)(random_rand() % (2 * TEMP_NOISE_DC + 1)) - TEMP_NOISE_DC;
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
  /* Os ACK dos alarmes ("K <seq>") sao tratados no passo 4b */
}
/*---------------------------------------------------------------------------*/
PROCESS_THREAD(udp_client_process, ev, data)
{
  static struct etimer periodic_timer;
  static char str[32];
  static unsigned seq;
  uip_ipaddr_t dest_ipaddr;
  int temp;

  PROCESS_BEGIN();

  simple_udp_register(&udp_conn, UDP_CLIENT_PORT, NULL,
                      UDP_SERVER_PORT, udp_rx_callback);

  /* Primeiro envio num instante aleatorio, para os sensores nao sincronizarem */
  etimer_set(&periodic_timer, random_rand() % READING_INTERVAL);
  while(1) {
    PROCESS_WAIT_EVENT_UNTIL(etimer_expired(&periodic_timer));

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

  PROCESS_END();
}
/*---------------------------------------------------------------------------*/
