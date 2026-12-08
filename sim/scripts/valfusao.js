/* Validacao da fusao de sensores (temperatura + fumo + humidade).
   Nevoeiro nos nos 6, 7 e 10: o sensor de fumo dispara (EV SMOKE), mas a
   fusao nao pode dar alarme. Fogo nos nos 12 e 20, e depois no no 7, que
   ja tem nevoeiro: a fusao tem de dar alarme e o ACK tem de voltar. */
var DURACAO_US = 300000000;
var EVENTOS = [ [120000000, 6, "fog"], [120000000, 7, "fog"], [120000000, 10, "fog"],
                [150000000, 12, "fire"], [180000000, 20, "fire"], [210000000, 7, "fire"] ];
var proximo = 0;
var comFogo = {}, comNevoeiro = {};
var tFire = {}, tSmoke = {}, tDetect = {}, tAck = {};
var bad = 0;
TIMEOUT(310000);
while(true) {
  YIELD();
  while(proximo < EVENTOS.length && time > EVENTOS[proximo][0]) {
    var e = EVENTOS[proximo];
    write(sim.getMoteWithID(e[1]), e[2]);
    log.log(time + " SCRIPT " + e[2] + " -> no " + e[1] + "\n");
    if(e[2] == "fire") { comFogo[e[1]] = true; } else { comNevoeiro[e[1]] = true; }
    proximo++;
  }
  if(time > DURACAO_US) {
    var ok = (bad == 0);
    var falsosSoFumo = 0, falsosFusao = 0;
    for(var n in comNevoeiro) {
      if(!(n in comFogo)) {
        if(n in tSmoke) { falsosSoFumo++; }
        if(n in tDetect) { falsosFusao++; ok = false; }
      }
    }
    for(var m in comFogo) {
      if(!(m in tAck)) { ok = false; }
      log.log("FOGO no=" + m + (m in comNevoeiro ? " (com nevoeiro)" : "")
              + " fire->detecao_s=" + ((tDetect[m] - tFire[m]) / 1000000).toFixed(1)
              + " detecao->ack_ms=" + ((tAck[m] - tDetect[m]) / 1000).toFixed(1) + "\n");
    }
    log.log("ALARMES_FALSOS so_fumo=" + falsosSoFumo + " com_fusao=" + falsosFusao + "\n");
    log.log("RESUMO bad=" + bad + "\n");
    if(ok) { log.testOK(); } else { log.testFailed(); }
  }
  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(f[1] == "FIRE") {
    tFire[id] = time;
  } else if(f[1] == "SMOKE") {
    tSmoke[id] = time;
  } else if(f[1] == "DETECT") {
    tDetect[id] = time;
  } else if(f[1] == "ACK") {
    tAck[id] = time;
  } else if(f[1] == "BAD") {
    bad++;
  }
}
