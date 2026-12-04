"""
Motor da voz Dora (Kokoro pf_dora) para o Guardiao. Roda no venv do Kokoro, nao no Guardiao:

    C:/Users/Pc/kokoro-voz/Scripts/python.exe -u voz_worker.py <pasta_cache>

Protocolo (uma linha JSON por mensagem):
  entrada  {"texto": "..."}                      -> gera (ou acha no cache) o audio da frase
  saida    {"pronto": true}                      -> modelo carregado
           {"texto": "...", "arquivo": "<wav>"}  -> audio pronto
           {"texto": "...", "erro": "..."}

O Guardiao copia este arquivo e o pronuncia.py para uma pasta sem acento antes de rodar
(o eSpeak do Kokoro falha com "Ç" no caminho).
"""
import hashlib
import json
import os
import re
import sys

import numpy as np
import soundfile as sf

from pronuncia import para_fala

VOZ = "pf_dora"
VELOCIDADE = 1.0

# O que so o Guardiao fala (o resto vem do dicionario do cockpit, pronuncia.py)
EXTRA = [
    ("RPP", "érre pê pê"),
    ("MAV", "máv"),
    ("CSI", "cê ésse í"),
    ("pts", "pontos"),
]


def preparar(texto: str) -> str:
    texto = re.sub(r"[−-]?R\$\s?([\d.]+)", lambda m: m.group(1).replace(".", "") + " reais", texto)
    for termo, fala in EXTRA:
        texto = re.sub(rf"(?<![\wÀ-ÿ]){re.escape(termo)}(?![\wÀ-ÿ])", fala, texto)
    return para_fala(texto)


def arquivo_da_frase(pasta: str, texto: str) -> str:
    chave = f"{VOZ}|{VELOCIDADE}|{texto}"
    return os.path.join(pasta, hashlib.sha1(chave.encode("utf-8")).hexdigest()[:16] + ".wav")


def responder(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    from kokoro import KPipeline

    pipeline = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
    responder({"pronto": True})
    for linha in sys.stdin:
        linha = linha.strip().lstrip("﻿")
        if not linha:
            continue
        try:
            texto = re.sub(r"\s+", " ", json.loads(linha)["texto"].strip())
            destino = arquivo_da_frase(pasta, texto)
            if not os.path.exists(destino):
                pedacos = [np.asarray(a) for _, _, a in pipeline(preparar(texto), voice=VOZ, speed=VELOCIDADE)]
                tmp = destino + ".tmp"
                sf.write(tmp, np.concatenate(pedacos), 24000, format="WAV", subtype="PCM_16")
                os.replace(tmp, destino)
            responder({"texto": texto, "arquivo": destino})
        except Exception as e:  # uma frase ruim nao derruba o motor
            responder({"texto": linha, "erro": repr(e)})


if __name__ == "__main__":
    main()
