/* Contrato entre o sensor e a raiz: portos UDP e formato das mensagens. */
#ifndef RPL_FIRE_H_
#define RPL_FIRE_H_

#define UDP_CLIENT_PORT 8765   /* sensores */
#define UDP_SERVER_PORT 5678   /* raiz */

/* Sensor -> raiz: "<tipo> <id> <seq> <temp_dC> <fumo_%> <humidade_%>" */
#define MSG_MEDICAO_FMT "%c %u %u %d %d %d"
#define MSG_LEITURA 'D'        /* leitura periodica */
#define MSG_ALARME  'A'        /* fogo confirmado; a raiz responde com ACK */

/* Raiz -> sensor: ACK do alarme com o numero de sequencia */
#define MSG_ACK_FMT "K %u"

#endif /* RPL_FIRE_H_ */
