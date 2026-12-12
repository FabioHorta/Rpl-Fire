/* Codigo partilhado pelos scripts: o gen_csc.py junta-o antes de cada um. */
var S = 1000000;   /* 1 segundo, em microssegundos (a unidade de "time") */
var bad = 0;       /* linhas "EV BAD": mensagens que a raiz nao percebeu */

/* Se a linha atual de um no for um evento "EV ...", regista-a no log com o
   instante e o ID e devolve os campos (f[1] = nome); senao devolve null. */
function evento() {
  if(!msg.startsWith("EV ")) { return null; }
  log.log(time + " " + id + " " + msg + "\n");
  var f = msg.split(" ");
  if(f[1] == "BAD") { bad++; }
  return f;
}
