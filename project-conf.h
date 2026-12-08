#ifndef PROJECT_CONF_H_
#define PROJECT_CONF_H_

/* Registar as mensagens de controlo RPL (DIS/DIO/DAO) no output dos nos */
#define LOG_CONF_LEVEL_RPL LOG_LEVEL_INFO

/* Funcao objetivo (ver Makefile: OF=of0). Os dois nos suportam as duas,
   para entenderem DIO de qualquer uma. */
#ifdef RPL_FIRE_OF0
#define RPL_CONF_OF_OCP RPL_OCP_OF0
#else
#define RPL_CONF_OF_OCP RPL_OCP_MRHOF
#endif
#define RPL_CONF_SUPPORTED_OFS { &rpl_of0, &rpl_mrhof }

/* O OF0 do Contiki-NG calcula o passo do rank a partir do ETX (RFC 6552
   permite-o). Com RPL_FIRE_OF0_FIXO o passo e fixo (3): o OF0 so conta
   saltos. Atencao: no RPL Lite esta opcao nao tem efeito, porque o
   rpl-lite/rpl-of0.c testa "#if RPL_OF0_FIXED_SR" (sempre 0) em vez de
   "#if RPL_OF0_SR == RPL_OF0_FIXED_SR"; o RPL Classic faz o teste certo. */
#ifdef RPL_FIRE_OF0_FIXO
#define RPL_OF0_CONF_SR RPL_OF0_FIXED_SR
#endif

/* Modo de operacao (ver Makefile: MOP=storing usa o RPL Classic) */
#ifdef RPL_FIRE_STORING
#define RPL_CONF_MOP RPL_MOP_STORING_NO_MULTICAST
#endif

#endif /* PROJECT_CONF_H_ */
