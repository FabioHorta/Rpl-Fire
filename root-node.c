/*
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions
 * are met:
 * 1. Redistributions of source code must retain the above copyright
 *    notice, this list of conditions and the following disclaimer.
 * 2. Redistributions in binary form must reproduce the above copyright
 *    notice, this list of conditions and the following disclaimer in the
 *    documentation and/or other materials provided with the distribution.
 * 3. Neither the name of the Institute nor the names of its contributors
 *    may be used to endorse or promote products derived from this software
 *    without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED BY THE INSTITUTE AND CONTRIBUTORS ``AS IS'' AND
 * ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 * ARE DISCLAIMED.  IN NO EVENT SHALL THE INSTITUTE OR CONTRIBUTORS BE LIABLE
 * FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 * DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
 * OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
 * HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
 * LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
 * OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
 * SUCH DAMAGE.
 *
 * This file is part of the Contiki operating system.
 *
 */

#include "contiki.h"
#include "net/routing/routing.h"
#include "net/netstack.h"
#include "net/ipv6/simple-udp.h"
#include "dev/serial-line.h"
#include "rpl-fire.h"
#include <stdio.h>
#include <string.h>

/* As linhas "EV ..." sao lidas pelos scripts do Cooja (os .js de sim/scripts, por
   posicao dos campos) e por analise/logs.py: mudar uma e mudar esses. */

#include "sys/log.h"
#define LOG_MODULE "App"
#define LOG_LEVEL LOG_LEVEL_INFO

static struct simple_udp_connection udp_conn;

PROCESS(udp_server_process, "UDP server");
AUTOSTART_PROCESSES(&udp_server_process);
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
  char buf[48];
  char type;
  unsigned id, seq;
  int temp, smoke, hum;
  uint16_t n;
  /* O pacote ainda esta no uip_buf: cada salto decrementou o hop limit */
  unsigned hops = UIP_TTL - UIP_IP_BUF->ttl + 1;

  /* Os dados nao terminam em '\0': copiar para um buffer local */
  n = datalen < sizeof(buf) - 1 ? datalen : sizeof(buf) - 1;
  memcpy(buf, data, n);
  buf[n] = '\0';

  /* Formato em rpl-fire.h */
  if(sscanf(buf, MSG_MEDICAO_FMT, &type, &id, &seq, &temp, &smoke, &hum) != 6) {
    printf("EV BAD\n");
    return;
  }

  if(type == MSG_LEITURA) {
    printf("EV RXD %u %u %u %d %d %d\n", id, seq, hops, temp, smoke, hum);
  } else if(type == MSG_ALARME) {
    printf("EV RXA %u %u %u %d %d %d\n", id, seq, hops, temp, smoke, hum);
    /* ACK a todas as copias: o ACK anterior pode ter-se perdido */
    snprintf(buf, sizeof(buf), MSG_ACK_FMT, seq);
    simple_udp_sendto(&udp_conn, buf, strlen(buf), sender_addr);
    printf("EV TXK %u %u\n", id, seq);
  } else {
    printf("EV BAD\n");
  }
}
/*---------------------------------------------------------------------------*/
PROCESS_THREAD(udp_server_process, ev, data)
{
  PROCESS_BEGIN();

  /* Initialize DAG root */
  NETSTACK_ROUTING.root_start();

  /* No Cooja, a raiz aparece a azul (ver MoteAttributes) */
  printf("#A color=blue\n");

  /* Initialize UDP connection */
  simple_udp_register(&udp_conn, UDP_SERVER_PORT, NULL,
                      UDP_CLIENT_PORT, udp_rx_callback);

  /* Comando "repair" pela porta serie (script do Cooja): reparacao global
     do RPL. A raiz incrementa a versao da DODAG e a arvore reconstroi-se. */
  while(1) {
    PROCESS_WAIT_EVENT_UNTIL(ev == serial_line_event_message);
    if(data != NULL && strcmp((char *)data, "repair") == 0) {
      printf("EV REPAIR\n");
      NETSTACK_ROUTING.global_repair("serial");
    }
  }

  PROCESS_END();
}
/*---------------------------------------------------------------------------*/
