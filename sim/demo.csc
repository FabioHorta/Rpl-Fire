<?xml version="1.0" encoding="UTF-8"?>
<simconf version="2022112801">
  <simulation>
    <title>rpl-fire DEMO: frente de fogo na serra</title>
    <randomseed>1</randomseed>
    <motedelay_us>1000000</motedelay_us>
    <radiomedium>
      org.contikios.cooja.radiomediums.UDGM
      <transmitting_range>60.0</transmitting_range>
      <interference_range>100.0</interference_range>
      <success_ratio_tx>1.0</success_ratio_tx>
      <success_ratio_rx>1.0</success_ratio_rx>
    </radiomedium>
    <events>
      <logoutput>40000</logoutput>
    </events>
    <motetype>
      org.contikios.cooja.contikimote.ContikiMoteType
      <description>root</description>
      <source>[CONTIKI_DIR]/examples/rpl-fire/root-node.c</source>
      <commands>$(MAKE) TARGET=cooja clean
$(MAKE) -j$(CPUS) root-node.cooja TARGET=cooja</commands>
      <moteinterface>org.contikios.cooja.interfaces.Position</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Battery</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiVib</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiMoteID</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRS232</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiBeeper</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.RimeAddress</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.IPAddress</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRadio</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiButton</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiPIR</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiClock</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiLED</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiCFS</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Mote2MoteRelations</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.MoteAttributes</moteinterface>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="0.0" y="67.5" z="30.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>1</id>
        </interface_config>
      </mote>
    </motetype>
    <motetype>
      org.contikios.cooja.contikimote.ContikiMoteType
      <description>sensor</description>
      <source>[CONTIKI_DIR]/examples/rpl-fire/sensor-node.c</source>
      <commands>$(MAKE) -j$(CPUS) sensor-node.cooja TARGET=cooja</commands>
      <moteinterface>org.contikios.cooja.interfaces.Position</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Battery</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiVib</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiMoteID</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRS232</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiBeeper</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.RimeAddress</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.IPAddress</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiRadio</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiButton</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiPIR</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiClock</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiLED</moteinterface>
      <moteinterface>org.contikios.cooja.contikimote.interfaces.ContikiCFS</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.Mote2MoteRelations</moteinterface>
      <moteinterface>org.contikios.cooja.interfaces.MoteAttributes</moteinterface>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="34.8" y="-4.5" z="19.8" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>2</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="51.0" y="50.7" z="23.1" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>3</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="56.8" y="87.9" z="22.3" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>4</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="53.9" y="139.6" z="18.5" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>5</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="84.7" y="2.4" z="16.4" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>6</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="100.3" y="54.3" z="17.1" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>7</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="90.1" y="92.4" z="18.1" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>8</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="77.4" y="128.1" z="17.4" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>9</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="143.0" y="-2.3" z="9.7" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>10</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="126.2" y="46.3" z="13.7" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>11</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="140.5" y="94.7" z="11.7" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>12</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="131.6" y="133.4" z="11.2" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>13</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="180.2" y="7.5" z="5.7" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>14</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="180.6" y="42.1" z="6.7" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>15</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="179.7" y="77.3" z="7.0" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>16</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="167.7" y="140.5" z="6.6" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>17</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="238.0" y="2.5" z="-1.5" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>18</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="222.1" y="36.1" z="1.4" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>19</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="225.1" y="103.0" z="0.9" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>20</id>
        </interface_config>
      </mote>
      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="232.3" y="136.1" z="-0.9" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>21</id>
        </interface_config>
      </mote>
    </motetype>
  </simulation>
  <plugin>
    org.contikios.cooja.plugins.Visualizer
    <plugin_config>
      <moterelations>true</moterelations>
      <skin>org.contikios.cooja.plugins.skins.IDVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.UDGMVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.TrafficVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.AttributeVisualizerSkin</skin>
      <viewport>4.2756 0.0 0.0 4.2756 70.0 69.3</viewport>
    </plugin_config>
    <bounds x="0" y="0" height="820" width="1250" z="1" />
  </plugin>
  <plugin>
    org.contikios.cooja.plugins.LogListener
    <plugin_config>
      <filter>EV </filter>
      <formatted_time />
      <coloring />
    </plugin_config>
    <bounds x="1250" y="0" height="820" width="650" z="2" />
  </plugin>
  <plugin>
    org.contikios.cooja.plugins.ScriptRunner
    <plugin_config>
      <script>
var S = 1000000;   
var bad = 0;       


function evento() {
  if(!msg.startsWith("EV ")) { return null; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(f[1] == "BAD") { bad++; }
  return f;
}

var FOGO = 1;
var REPAIR_S = 0;
var VELOCIDADE = 0.5;
var ARDE_S = 60;
var INICIO_S = 180;
var NEVOEIRO = [7,11];
var NEVOEIRO_S = 150;
var FOLGA_S = 30;

TIMEOUT(10800000);   

function xy(m) {
  var p = m.getInterfaces().getPosition();
  return [p.getXCoordinate(), p.getYCoordinate()];
}
function distancia(a, b) {
  return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]));
}
function seg(t) { return (t / S).toFixed(3); }   


var raiz = xy(sim.getMoteWithID(1));
var motes = sim.getMotes();
var ignicao = null, maxRaiz = -1;
for(var i = 0; i &lt; motes.length; i++) {
  var m = motes[i];
  if(m.getID() == 1) { continue; }
  var d = distancia(xy(m), raiz);
  if(d &gt; maxRaiz) { maxRaiz = d; ignicao = xy(m); }
}


var dist = {};
var ordem = [];
var maxDist = 0;
for(var i = 0; i &lt; motes.length; i++) {
  var sid = motes[i].getID();   
  if(sid == 1) { continue; }
  dist[sid] = distancia(xy(motes[i]), ignicao);
  if(dist[sid] &gt; maxDist) { maxDist = dist[sid]; }
  ordem.push(sid);
}
ordem.sort(function(a, b) { return dist[a] - dist[b]; });
var FIM_US = FOGO ? (INICIO_S + maxDist / VELOCIDADE + ARDE_S + FOLGA_S) * S
                  : (INICIO_S + 600) * S;
log.log("FOGO ignicao=(" + ignicao[0].toFixed(0) + "," + ignicao[1].toFixed(0)
        + ") velocidade=" + VELOCIDADE + "m/s arde_s=" + ARDE_S
        + " inicio_s=" + INICIO_S + " fim_s=" + seg(FIM_US) + "\n");

var proximo = 0, nevoeiroFeito = false;
var tFire = {}, tDetect = {}, tRxa = {}, tAck = {}, tBurn = {};
var saltos = {}, tentativas = {};
var pai = {};
var orfaos = {};
var reconv = [];
var repairFeito = false;
var ctrl = {};
function conta(tipo) {
  var bin = Math.floor(time / (10 * S)) * 10;
  if(!(bin in ctrl)) { ctrl[bin] = { dio: 0, dao: 0, daoack: 0, dis: 0 }; }
  ctrl[bin][tipo]++;
}

while(true) {
  YIELD();

  
  if(!nevoeiroFeito &amp;&amp; time &gt;= NEVOEIRO_S * S) {
    for(var i = 0; i &lt; NEVOEIRO.length; i++) {
      write(sim.getMoteWithID(NEVOEIRO[i]), "fog");
    }
    if(NEVOEIRO.length &gt; 0) { log.log(time + " SCRIPT fog -&gt; " + NEVOEIRO.join(",") + "\n"); }
    nevoeiroFeito = true;
  }

  
  if(REPAIR_S &gt; 0 &amp;&amp; !repairFeito &amp;&amp; time &gt;= REPAIR_S * S) {
    write(sim.getMoteWithID(1), "repair");
    log.log(time + " SCRIPT repair -&gt; raiz\n");
    repairFeito = true;
  }

  
  if(FOGO &amp;&amp; time &gt;= INICIO_S * S) {
    var raio = VELOCIDADE * (time - INICIO_S * S) / S;
    while(proximo &lt; ordem.length &amp;&amp; dist[ordem[proximo]] &lt;= raio) {
      var alvo = ordem[proximo];
      write(sim.getMoteWithID(alvo), "fire");
      tFire[alvo] = time;
      log.log(time + " SCRIPT fire -&gt; " + alvo + " (raio " + raio.toFixed(0) + " m)\n");
      proximo++;
    }
  }

  
  for(var n in tFire) {
    if(!(n in tBurn) &amp;&amp; time &gt;= tFire[n] + ARDE_S * S) {
      sim.removeMote(sim.getMoteWithID(parseInt(n)));
      tBurn[n] = time;
      log.log(time + " SCRIPT ardeu " + n + "\n");
      for(var f in pai) {
        if(pai[f] == n &amp;&amp; !(f in tBurn)) { orfaos[f] = { morto: n, t: time }; }
      }
    }
  }

  
  if(time &gt;= FIM_US) {
    var nSens = ordem.length, nDet = 0, nEntregue = 0, nAck = 0;
    var somaLat = 0, somaLatAck = 0;
    for(var k = 0; k &lt; ordem.length; k++) {
      var s = ordem[k];
      var entregue = (s in tRxa) &amp;&amp; (!(s in tBurn) || tRxa[s] &lt; tBurn[s]);
      var ackOk = (s in tAck) &amp;&amp; (!(s in tBurn) || tAck[s] &lt; tBurn[s]);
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
    for(var r = 0; r &lt; reconv.length; r++) { somaReconv += reconv[r]; }
    log.log("RESUMO_FOGO sensores=" + nSens + " detetados=" + nDet
            + " entregues_antes_arder=" + nEntregue
            + " ack_antes_arder=" + nAck
            + " lat_raiz_media_ms=" + (nEntregue ? (somaLat / nEntregue / 1000).toFixed(1) : "-")
            + " lat_ack_media_ms=" + (nAck ? (somaLatAck / nAck / 1000).toFixed(1) : "-")
            + " reconvergencias=" + reconv.length
            + " reconv_media_s=" + (reconv.length ? (somaReconv / reconv.length).toFixed(1) : "-")
            + " orfaos_sem_pai=" + semPai
            + " bad=" + bad + "\n");
    for(var b in ctrl) {
      log.log("CTRL " + b + " dio=" + ctrl[b].dio + " dao=" + ctrl[b].dao
              + " daoack=" + ctrl[b].daoack + " dis=" + ctrl[b].dis + "\n");
    }
    
    var nDio = 0;
    for(var b in ctrl) { nDio += ctrl[b].dio; }
    if(nDio == 0) {
      log.log("ERRO: nenhum DIO contado nos logs do RPL\n");
      log.testFailed();
    } else {
      log.testOK();
    }
  }

  
  if(msg.indexOf("RPL") &gt;= 0) {
    var low = msg.toLowerCase();
    if(low.indexOf("sending a") &gt;= 0 || low.indexOf("sending unicast-dio") &gt;= 0) {
      if(low.indexOf("dio") &gt;= 0) { conta("dio"); }
      else if(low.indexOf("dao") &gt;= 0 &amp;&amp; low.indexOf("ack") &gt;= 0) { conta("daoack"); }
      else if(low.indexOf("dao") &gt;= 0) { conta("dao"); }
      else if(low.indexOf("dis") &gt;= 0) { conta("dis"); }
    }
    if(id == 1 &amp;&amp; low.indexOf("routing links in total") &gt;= 0) {
      log.log(time + " TABELA " + low.split("links: ")[1].split(" ")[0] + "\n");
    }
  }

  var c = evento();
  if(c === null) { continue; }
  if(c[1] == "DETECT") {
    tDetect[id] = time;
  } else if(id == 1 &amp;&amp; c[1] == "RXA") {
    if(!(c[2] in tRxa)) { tRxa[c[2]] = time; saltos[c[2]] = c[4]; }
  } else if(c[1] == "ACK") {
    tAck[id] = time;
    tentativas[id] = c[3];
  } else if(c[1] == "PARENT") {
    pai[id] = c[2];
    
    if((id in orfaos) &amp;&amp; c[2] != "0" &amp;&amp; c[2] != orfaos[id].morto) {
      var dt = (time - orfaos[id].t) / S;
      reconv.push(dt);
      log.log("RECONV " + id + " perdeu=" + orfaos[id].morto + " novo=" + c[2]
              + " dt_s=" + dt.toFixed(1) + "\n");
      delete orfaos[id];
    }
  }
}
</script>
      <active>true</active>
    </plugin_config>
    <bounds x="0" y="820" height="260" width="1900" z="3" />
  </plugin>
</simconf>
