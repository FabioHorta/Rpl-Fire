/* Cenario C: escolha do pai com ligacoes com perdas (OF0 contra MRHOF).
   Topologia escolha.txt: o sensor C (4) pode ir pelo no P (2), a 49 m (com
   perdas), ou pelo no Q (3), a 26 m. Q chega a raiz por P (3 saltos para C)
   ou diretamente, a 46 m e tambem com perdas (2 saltos para C).
   Mede: tempo com cada pai, leituras entregues (PRR), saltos medidos na
   raiz e latencia media das leituras. Correr com MRHOF (por omissao) e com OF0 (--make-args OF=of0). */
var C = 4;
var S = 1000000;
var T_INICIO = 120 * S;   /* ignora a formacao da rede */
var T_FIM = 1200 * S;
TIMEOUT(1300000);
var paiAtual = "0", tUltimaMudanca = 0;
var tempoCom = {};
var mudancas = 0;
var ntx = 0, nrx = 0, somaSaltos = 0, bad = 0;
var tTx = {}, somaLat = 0;
function acumula(agora) {
  var inicio = Math.max(tUltimaMudanca, T_INICIO);
  if(agora > inicio) {
    tempoCom[paiAtual] = (tempoCom[paiAtual] || 0) + (agora - inicio);
  }
  tUltimaMudanca = agora;
}
while(true) {
  YIELD();
  if(time >= T_FIM) {
    acumula(T_FIM);
    var linha = "PAIS(no:%tempo)";
    for(var p in tempoCom) {
      linha += " " + p + ":" + (100 * tempoCom[p] / (T_FIM - T_INICIO)).toFixed(0);
    }
    log.log(linha + "\n");
    log.log("ESCOLHA tx=" + ntx + " rx=" + nrx + " prr=" + (ntx ? (nrx / ntx).toFixed(3) : "-")
            + " saltos_medios=" + (nrx ? (somaSaltos / nrx).toFixed(2) : "-")
            + " latencia_media_ms=" + (nrx ? (somaLat / nrx / 1000).toFixed(1) : "-")
            + " mudancas_de_pai=" + mudancas + " bad=" + bad + "\n");
    if(bad == 0) { log.testOK(); } else { log.testFailed(); }
  }
  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(id == C && f[1] == "PARENT") {
    acumula(time);
    if(time > T_INICIO) { mudancas++; }
    paiAtual = f[2];
  } else if(id == C && f[1] == "TXD" && time > T_INICIO) {
    ntx++;
    tTx[f[2]] = time;
  } else if(id == 1 && f[1] == "RXD" && f[2] == C && time > T_INICIO) {
    nrx++;
    somaSaltos += parseInt(f[4]);
    if(f[3] in tTx) { somaLat += time - tTx[f[3]]; }
  } else if(f[1] == "BAD") {
    bad++;
  }
}
