/* Validacao do passo 5a: grelha de sensores so com leituras periodicas.
   Verifica que todos os sensores entram no DODAG e que as leituras chegam
   a raiz. Regista a distribuicao do numero de saltos e a arvore RPL
   (pai de cada no, por camadas); a profundidade de cada no na arvore tem
   de coincidir com os saltos medidos na raiz. */
var DURACAO_US = 400000000;
var nSensores = sim.getMotes().length - 1;
var ntx = 0, nrx = 0, bad = 0;
var primeiraRx = {};
var saltosDoNo = {};
var histSaltos = {};
var pai = {};
var errArvore = 0;
TIMEOUT(410000);
while(true) {
  YIELD();
  if(time > DURACAO_US) {
    var ligados = Object.keys(primeiraRx).length;
    log.log("RESUMO sensores=" + nSensores + " ligados=" + ligados
            + " tx=" + ntx + " rx=" + nrx + " entrega=" + (nrx / ntx).toFixed(3)
            + " bad=" + bad + "\n");
    for(var s in saltosDoNo) {
      var h0 = saltosDoNo[s];
      histSaltos[h0] = (histSaltos[h0] || 0) + 1;
    }
    var linha = "SALTOS(saltos:nos)";
    for(var h in histSaltos) { linha += " " + h + ":" + histSaltos[h]; }
    log.log(linha + "\n");
    var ligacao = "PRIMEIRA_RX_s";
    for(var n in primeiraRx) { ligacao += " " + n + "@" + (primeiraRx[n] / 1000000).toFixed(0); }
    log.log(ligacao + "\n");
    /* Profundidade na arvore: segue a cadeia de pais ate a raiz (ID 1) */
    var camadas = {};
    for(var m in pai) {
      var d = 0, cur = m;
      while(cur != 1 && cur in pai && d < 20) { cur = pai[cur]; d++; }
      if(cur != 1) { errArvore++; continue; }
      if(!(d in camadas)) { camadas[d] = []; }
      camadas[d].push(m + "->" + pai[m]);
      if(m in saltosDoNo && saltosDoNo[m] != d) { errArvore++; }
    }
    for(var c in camadas) { log.log("CAMADA " + c + ": " + camadas[c].join(" ") + "\n"); }
    log.log("ARVORE erros=" + errArvore + "\n");
    if(ligados == nSensores && nrx >= 0.95 * ntx && bad == 0 && errArvore == 0) {
      log.testOK();
    } else {
      log.testFailed();
    }
  }
  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(f[1] == "TXD") {
    ntx++;
  } else if(id == 1 && f[1] == "RXD") {
    nrx++;
    var no = f[2], saltos = f[4];
    if(!(no in primeiraRx)) { primeiraRx[no] = time; }
    saltosDoNo[no] = saltos;
  } else if(f[1] == "PARENT") {
    if(f[2] == "0") { delete pai[id]; } else { pai[id] = f[2]; }
  } else if(f[1] == "BAD") {
    bad++;
  }
}
