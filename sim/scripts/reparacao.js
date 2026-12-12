/* Cenarios de reparacao do RPL na topologia em losango
   (raiz 1, pais possiveis 2 e 3, sensor C = 4).

   A  O pai de C morre sem aviso (e removido).
      Prova: C deteta a perda e escolhe o outro pai; as leituras continuam.
   B  A ligacao de C ao pai parte-se, mas o pai continua vivo (C e afastado
      para fora do alcance do pai e dentro do alcance do outro). Mais tarde,
      C volta a posicao original.
      Prova: C escolhe outro caminho; regista se volta ao pai antigo.
   D  C fica isolado (fora do alcance de todos), deteta fogo nesse periodo e
      depois volta ao alcance.
      Prova: o alarme e retransmitido pela aplicacao (EV NOROUTE) e entregue
      quando C se volta a ligar. Nota: no RPL Lite, as tentativas falhadas
      deixam o ETX para os vizinhos acima do maximo do MRHOF (4) e essas
      estatisticas continuam "frescas" (sem probing); C so se religa quando
      sai da DAG, RPL_DELAY_BEFORE_LEAVING (5 min) depois de perder o pai.
   E  Como B, mas o fogo e detetado logo a seguir a quebra da ligacao.
      Prova: quanto demora o ACK a voltar depois de C mudar de pai (em
      non-storing a raiz precisa de um DAO novo para a rota descendente).
      Correr com MOP=storing para comparar.

   Parametro: CENARIO = "A", "B", "D" ou "E". */
var CENARIO = "{{CENARIO}}";
var C = 4;
var T_EVENTO = 200 * S;
var T_VOLTA = T_EVENTO + 120 * S;
var T_FIM = (CENARIO == "D" ? 760 : 420) * S;
TIMEOUT(800000);

function mover(id, x, y) {
  sim.getMoteWithID(id).getInterfaces().getPosition().setCoordinates(x, y, 0);
  log.log(time + " SCRIPT move " + id + " -> (" + x + "," + y + ")\n");
}
function seg(t) { return (t / S).toFixed(1); }

var pai = {};
var paiAntigo = -1, outro = -1;
var feito = {};
var tPerdeu = -1, tNovoPai = -1, novoPai = -1;
var tLeituraDepois = -1, tDetect = -1, tRxa = -1, tAck = -1, tentativas = -1;
var noroute = 0;
var tReligou = -1;

while(true) {
  YIELD();

  /* O evento do cenario, aos 200 s (com a rede ja convergida) */
  if(CENARIO == "E" && !feito.fogo && time >= T_EVENTO - 16 * S) {
    /* fogo 16 s antes da quebra: a detecao (cerca de 17 s) cai logo a seguir */
    write(sim.getMoteWithID(C), "fire");
    log.log(time + " SCRIPT fire -> " + C + "\n");
    feito.fogo = true;
  }
  if(!feito.evento && time >= T_EVENTO) {
    paiAntigo = parseInt(pai[C]);
    outro = (paiAntigo == 2) ? 3 : 2;
    log.log(time + " SCRIPT cenario " + CENARIO + ": pai de " + C + " = " + paiAntigo + "\n");
    if(CENARIO == "A") {
      sim.removeMote(sim.getMoteWithID(paiAntigo));
      log.log(time + " SCRIPT removido " + paiAntigo + "\n");
    } else if(CENARIO == "B" || CENARIO == "E") {
      /* para o lado do outro pai: fora do alcance do pai antigo */
      mover(C, 75, (outro == 2) ? 45 : -45);
    } else if(CENARIO == "D") {
      mover(C, 300, 300);
    }
    feito.evento = true;
  }
  if(CENARIO == "D" && !feito.fogo && time >= T_EVENTO + 5 * S) {
    write(sim.getMoteWithID(C), "fire");
    log.log(time + " SCRIPT fire -> " + C + "\n");
    feito.fogo = true;
  }
  if((CENARIO == "B" || CENARIO == "D") && !feito.volta && time >= T_VOLTA) {
    mover(C, 75, 0);
    feito.volta = true;
  }

  /* Resultado */
  if(time >= T_FIM) {
    log.log("CENARIO " + CENARIO + " pai_antigo=" + paiAntigo + " novo_pai=" + novoPai
            + " perda_detetada_s=" + (tPerdeu > 0 ? seg(tPerdeu - T_EVENTO) : "-")
            + " novo_pai_s=" + (tNovoPai > 0 ? seg(tNovoPai - T_EVENTO) : "-")
            + " primeira_leitura_s=" + (tLeituraDepois > 0 ? seg(tLeituraDepois - T_EVENTO) : "-")
            + " pai_final=" + pai[C]
            + (CENARIO == "D" ? " religou_apos_voltar_s=" + (tReligou > 0 ? seg(tReligou - T_VOLTA) : "-") : "")
            + "\n");
    if(tDetect > 0) {
      log.log("ALARME detecao_s=" + seg(tDetect - T_EVENTO)
              + " raiz_ms=" + (tRxa > 0 ? ((tRxa - tDetect) / 1000).toFixed(1) : "-")
              + " ack_ms=" + (tAck > 0 ? ((tAck - tDetect) / 1000).toFixed(1) : "-")
              + " tentativas=" + tentativas + " noroute=" + noroute + "\n");
    }
    var ok = (bad == 0);
    if(CENARIO == "A" || CENARIO == "B" || CENARIO == "E") {
      ok = ok && (novoPai == outro) && (tLeituraDepois > 0 || CENARIO == "E");
    }
    if(CENARIO == "D" || CENARIO == "E") {
      ok = ok && (tAck > 0);
    }
    if(CENARIO == "D") {
      ok = ok && (noroute > 0);
    }
    /* E so faz sentido se a detecao cair depois da quebra: o fogo e enviado
       16 s antes porque o sensor demora cerca de 17 s (sensor-node.c) */
    if(CENARIO == "E") {
      ok = ok && (tDetect > T_EVENTO);
    }
    if(ok) { log.testOK(); } else { log.testFailed(); }
  }

  var f = evento();
  if(f === null) { continue; }
  if(id == C && f[1] == "PARENT") {
    pai[C] = f[2];
    if(feito.volta && f[2] != "0" && tReligou < 0) { tReligou = time; }
    if(feito.evento && tNovoPai < 0) {
      if(f[2] == "0" && tPerdeu < 0) { tPerdeu = time; }
      if(f[2] != "0" && parseInt(f[2]) != paiAntigo) {
        if(tPerdeu < 0) { tPerdeu = time; }
        tNovoPai = time;
        novoPai = parseInt(f[2]);
      }
    }
  } else if(f[1] == "PARENT") {
    pai[id] = f[2];
  } else if(id == 1 && f[1] == "RXD" && f[2] == C && feito.evento && tLeituraDepois < 0) {
    tLeituraDepois = time;
  } else if(id == C && f[1] == "DETECT") {
    tDetect = time;
  } else if(id == 1 && f[1] == "RXA" && f[2] == C && tRxa < 0) {
    tRxa = time;
  } else if(id == C && f[1] == "ACK") {
    tAck = time;
    tentativas = f[3];
  } else if(id == C && f[1] == "NOROUTE") {
    noroute++;
  }
}
