/* Passo 6: frente de fogo.
   O fogo comeca no sensor mais afastado da raiz (o vale) e alarga-se em
   circulo a velocidade constante. Quando a frente chega a um sensor, o
   script envia-lhe "fire" pela porta serie; ARDE_S segundos depois o sensor
   ardeu e e removido da simulacao. A raiz nunca arde (border router).
   Opcionalmente, alguns sensores recebem "fog" (nevoeiro) antes do fogo.

   Mede, para cada sensor: se o alarme chegou a raiz e se o ACK voltou
   antes de o sensor arder, e as latencias. Quando um sensor arde, os filhos
   dele no RPL ficam orfaos: mede quanto tempo cada um demora a ter pai novo
   (reconvergencia; resolucao de 1 s, porque o sensor verifica o pai a cada
   segundo).

   Parametros (preenchidos pelo gen_csc.py com --param):
     VELOCIDADE  m/s da frente de fogo
     ARDE_S      segundos entre a chegada do fogo e o sensor arder
     INICIO_S    instante em que o fogo comeca (depois de a rede convergir)
     NEVOEIRO    IDs com nevoeiro, separados por virgulas (ou vazio)
     NEVOEIRO_S  instante em que cai o nevoeiro */
var VELOCIDADE = {{VELOCIDADE}};
var ARDE_S = {{ARDE_S}};
var INICIO_S = {{INICIO_S}};
var NEVOEIRO = [{{NEVOEIRO}}];
var NEVOEIRO_S = {{NEVOEIRO_S}};
var FOLGA_S = 30;
var S = 1000000;

TIMEOUT(3600000);

function xy(m) {
  var p = m.getInterfaces().getPosition();
  return [p.getXCoordinate(), p.getYCoordinate()];
}
function distancia(a, b) {
  return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]));
}
function seg(t) { return (t / S).toFixed(1); }

/* Ponto de ignicao: o sensor mais afastado da raiz */
var raiz = xy(sim.getMoteWithID(1));
var motes = sim.getMotes();
var ignicao = null, maxRaiz = -1;
for(var i = 0; i < motes.length; i++) {
  var m = motes[i];
  if(m.getID() == 1) { continue; }
  var d = distancia(xy(m), raiz);
  if(d > maxRaiz) { maxRaiz = d; ignicao = xy(m); }
}

/* Distancia de cada sensor a ignicao; ordem de chegada da frente */
var dist = {};
var ordem = [];
var maxDist = 0;
for(var i = 0; i < motes.length; i++) {
  var sid = motes[i].getID();   /* nao usar "id": e a variavel do Cooja */
  if(sid == 1) { continue; }
  dist[sid] = distancia(xy(motes[i]), ignicao);
  if(dist[sid] > maxDist) { maxDist = dist[sid]; }
  ordem.push(sid);
}
ordem.sort(function(a, b) { return dist[a] - dist[b]; });
var FIM_US = (INICIO_S + maxDist / VELOCIDADE + ARDE_S + FOLGA_S) * S;
log.log("FOGO ignicao=(" + ignicao[0].toFixed(0) + "," + ignicao[1].toFixed(0)
        + ") velocidade=" + VELOCIDADE + "m/s arde_s=" + ARDE_S
        + " inicio_s=" + INICIO_S + " fim_s=" + seg(FIM_US) + "\n");

var proximo = 0, nevoeiroFeito = false;
var tFire = {}, tDetect = {}, tRxa = {}, tAck = {}, tBurn = {};
var saltos = {}, tentativas = {};
var pai = {};
var orfaos = {};
var reconv = [];
var bad = 0;

while(true) {
  YIELD();

  /* Nevoeiro */
  if(!nevoeiroFeito && time >= NEVOEIRO_S * S) {
    for(var i = 0; i < NEVOEIRO.length; i++) {
      write(sim.getMoteWithID(NEVOEIRO[i]), "fog");
    }
    if(NEVOEIRO.length > 0) { log.log(time + " SCRIPT fog -> " + NEVOEIRO.join(",") + "\n"); }
    nevoeiroFeito = true;
  }

  /* Avanco da frente: raio = velocidade x tempo desde o inicio */
  if(time >= INICIO_S * S) {
    var raio = VELOCIDADE * (time - INICIO_S * S) / S;
    while(proximo < ordem.length && dist[ordem[proximo]] <= raio) {
      var alvo = ordem[proximo];
      write(sim.getMoteWithID(alvo), "fire");
      tFire[alvo] = time;
      log.log(time + " SCRIPT fire -> " + alvo + " (raio " + raio.toFixed(0) + " m)\n");
      proximo++;
    }
  }

  /* Sensores que ja arderam: remover e marcar os filhos como orfaos */
  for(var n in tFire) {
    if(!(n in tBurn) && time >= tFire[n] + ARDE_S * S) {
      sim.removeMote(sim.getMoteWithID(parseInt(n)));
      tBurn[n] = time;
      log.log(time + " SCRIPT ardeu " + n + "\n");
      for(var f in pai) {
        if(pai[f] == n && !(f in tBurn)) { orfaos[f] = { morto: n, t: time }; }
      }
    }
  }

  /* Fim: resumo por sensor e global */
  if(time >= FIM_US) {
    var nSens = ordem.length, nDet = 0, nEntregue = 0, nAck = 0;
    var somaLat = 0, somaLatAck = 0;
    for(var k = 0; k < ordem.length; k++) {
      var s = ordem[k];
      var entregue = (s in tRxa) && (!(s in tBurn) || tRxa[s] < tBurn[s]);
      var ackOk = (s in tAck) && (!(s in tBurn) || tAck[s] < tBurn[s]);
      if(s in tDetect) { nDet++; }
      if(entregue) { nEntregue++; somaLat += tRxa[s] - tDetect[s]; }
      if(ackOk) { nAck++; somaLatAck += tAck[s] - tDetect[s]; }
      log.log("NO " + s + " dist_m=" + dist[s].toFixed(0) + " saltos=" + saltos[s]
              + " fire_s=" + (s in tFire ? seg(tFire[s]) : "-")
              + " detecao_s=" + (s in tDetect ? seg(tDetect[s]) : "-")
              + " raiz_s=" + (s in tRxa ? seg(tRxa[s]) : "-")
              + " ack_s=" + (s in tAck ? seg(tAck[s]) : "-")
              + " ardeu_s=" + (s in tBurn ? seg(tBurn[s]) : "-")
              + " tentativas=" + (s in tentativas ? tentativas[s] : "-")
              + " entregue=" + (entregue ? 1 : 0) + " ack=" + (ackOk ? 1 : 0) + "\n");
    }
    var semPai = 0;
    for(var o in orfaos) { if(!(o in tBurn)) { semPai++; } }
    var somaReconv = 0;
    for(var r = 0; r < reconv.length; r++) { somaReconv += reconv[r]; }
    log.log("RESUMO_FOGO sensores=" + nSens + " detetados=" + nDet
            + " entregues_antes_arder=" + nEntregue
            + " ack_antes_arder=" + nAck
            + " lat_raiz_media_ms=" + (nEntregue ? (somaLat / nEntregue / 1000).toFixed(1) : "-")
            + " lat_ack_media_ms=" + (nAck ? (somaLatAck / nAck / 1000).toFixed(1) : "-")
            + " reconvergencias=" + reconv.length
            + " reconv_media_s=" + (reconv.length ? (somaReconv / reconv.length).toFixed(1) : "-")
            + " orfaos_sem_pai=" + semPai
            + " bad=" + bad + "\n");
    log.testOK();
  }

  if(!msg.startsWith("EV ")) { continue; }
  log.log(time + " " + id + " " + msg + "\n");
  var c = msg.split(" ");
  if(c[1] == "DETECT") {
    tDetect[id] = time;
  } else if(id == 1 && c[1] == "RXA") {
    if(!(c[2] in tRxa)) { tRxa[c[2]] = time; saltos[c[2]] = c[4]; }
  } else if(c[1] == "ACK") {
    tAck[id] = time;
    tentativas[id] = c[3];
  } else if(c[1] == "PARENT") {
    pai[id] = c[2];
    /* Orfao que encontrou um pai novo (vivo): reconvergiu */
    if((id in orfaos) && c[2] != "0" && c[2] != orfaos[id].morto) {
      var dt = (time - orfaos[id].t) / S;
      reconv.push(dt);
      log.log("RECONV " + id + " perdeu=" + orfaos[id].morto + " novo=" + c[2]
              + " dt_s=" + dt.toFixed(1) + "\n");
      delete orfaos[id];
    }
  } else if(c[1] == "BAD") {
    bad++;
  }
}
