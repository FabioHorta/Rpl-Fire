"""
Como correr um comando no contentor Docker, com o contiki-ng montado. Usado
pelas experiencias e pelas gravacoes do video.
"""
import os
import subprocess
from pathlib import Path

PROJETO = Path(__file__).resolve().parent.parent          # examples/rpl-fire
CONTIKI = PROJETO.parent.parent                            # raiz do contiki-ng


def dentro(caminho):
    """Caminho de um ficheiro do contiki-ng visto de dentro do contentor."""
    return "/home/user/contiki-ng/" + str(Path(caminho).relative_to(CONTIKI))


def correr(imagem, comando, **opcoes):
    """Corre `comando` (bash) na imagem; `opcoes` vao para o subprocess.run."""
    return subprocess.run(["docker", "run", "--rm",
                           "--mount", f"type=bind,source={CONTIKI},destination=/home/user/contiki-ng",
                           "-e", f"LOCAL_UID={os.getuid()}", "-e", f"LOCAL_GID={os.getgid()}",
                           imagem, "bash", "-c", comando], **opcoes)
