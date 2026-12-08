/* Validacao do passo 4c: alarme com retransmissao ate ao ACK.
   Na grelha 4x5, depois de a rede convergir, envia "fire" a tres nos a
   distancias diferentes da raiz: no 4 (1 salto), no 12 (3 saltos) e
   no 20 (5 saltos). Cada alarme tem de chegar a raiz e o ACK tem de
   voltar ao sensor. Mede a latencia detecao -> raiz e detecao -> ACK. */
var DURACAO_US = 300000000;
var FOGOS = [ [150000000, 4], [180000000, 12], [210000000, 20] ];
var proximoFogo = 0;
var tDetect = {}, tRxRaiz = {}, tAck = {}, tentativas = {}, saltos = {};
var bad = 0, erros = 0;
TIMEOUT(310000);
while(true) {
  YIELD();
  if(proximoFogo < FOGOS.length && time > FOGOS[proximoFogo][0]) {
    var alvo = FOGOS[proximoFogo][1];
    write(sim.getMoteWithID(alvo), "fire");
    log.log(time + " SCRIPT fire -> no " + alvo + "\n");
    proximoFogo++;
  }
  if(time > DURACAO_US) {
    var ok = (bad == 0 && erros == 0);
    for(var i = 0; i < FOGOS.length; i++) {
      var n = FOGOS[i][1];
      if(!(n in tAck)) { ok = false; }
      log.log("ALARME no=" + n + " saltos=" + saltos[n]
              + " detecao->raiz_ms=" + ((tRxRaiz[n] - tDetect[n]) / 1000).toFixed(1)
              + " detecao->ack_ms=" + ((tAck[n] - tDetect[n]) / 1000).toFixed(1)
              + " tentativas=" + tentativas[n] + "\n");
    }
    log.log("RESUMO bad=" + bad + " erros=" + erros + "\n");
    if(ok) { log.testOK(); } else { log.testFailed(); }
  }
  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(f[1] == "DETECT") {
    tDetect[id] = time;
  } else if(id == 1 && f[1] == "RXA") {
    var no = f[2];
    if(!(no in tRxRaiz)) { tRxRaiz[no] = time; saltos[no] = f[4]; }
  } else if(f[1] == "ACK") {
    if(id in tAck) { erros++; }
    tAck[id] = time;
    tentativas[id] = f[3];
  } else if(f[1] == "BAD") {
    bad++;
  }
}
