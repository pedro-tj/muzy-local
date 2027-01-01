# Muzy Local 👽

Assistente de IA **local e offline**: interface web simples para conversar com um
modelo do [Ollama](https://ollama.com) rodando no seu próprio computador, com
**voz de saída** (Piper, se instalado; senão a voz do navegador) e **microfone**
com transcrição local ([faster-whisper](https://github.com/SYSTRAN/faster-whisper)).
Nada sai da sua máquina: sem internet, sem conta, sem custo por uso.

Feito pensando no **BigLinux**, que já vem com muita coisa instalada (Python,
Ollama e ferramentas de IA nas edições recentes) — mas funciona em qualquer
Linux, e também em Windows/macOS com os mesmos passos.

## O que precisa instalar

| Peça | Para quê | BigLinux / Arch | Outras distros |
|---|---|---|---|
| Python 3.10+ | rodar a interface | já vem | `python3` do gerenciador de pacotes |
| Ollama | rodar o modelo de IA local | já vem / `pacman -S ollama` | instalador em ollama.com |
| Um modelo | o "cérebro" | `ollama pull qwen2.5-coder:3b` | idem |
| faster-whisper | microfone (opcional) | via venv, ver abaixo | via venv |
| Piper + voz pt_BR | voz natural (opcional) | pacote/AUR ou binário do projeto | binário do projeto |

Modelo pequeno (3–4B) roda bem em placa de vídeo modesta ou só na CPU.
Com 8 GB+ de VRAM dá para usar modelos de 7–8B, bem mais capazes.

## Como rodar

1. Garanta o Ollama rodando e um modelo baixado:
   `ollama pull qwen2.5-coder:3b`
2. Nesta pasta: `python3 muzy_local.py`
3. Abra no navegador: http://localhost:8765
4. Escolha o modelo no topo e converse. A caixinha "falar respostas"
   faz ele ler as respostas em voz alta.

## Microfone (transcrição offline)

O reconhecimento de voz do navegador nem sempre funciona no Linux, então o
botão de microfone grava e transcreve no próprio PC:

```bash
python3 -m venv venv
venv/bin/pip install faster-whisper
venv/bin/python muzy_local.py
```

> No Arch/BigLinux o pip do sistema é bloqueado (PEP 668, "externally
> managed environment") — por isso o venv dentro da pasta do projeto.

Na primeira transcrição ele baixa o modelo "small" (~500 MB); depois, offline.
Clique no 🎤, fale, clique de novo para parar e enviar.
Confira se o microfone está ligado e permitido para o site no navegador.

## Personalidade e memória

Copie `memoria.exemplo.txt` para `memoria.txt` e edite com o que o assistente
deve lembrar de você em toda conversa. O prompt base fica em `muzy_local.py`
(constante `SYSTEM`). **Não coloque senhas nem dados sensíveis na memória** —
o `memoria.txt` fica fora do Git pelo `.gitignore`.

## Limites honestos

- Modelo pequeno erra e pode inventar, inclusive justificativas. Confira o
  que importa.
- Sem internet: não acessa contas, não posta nada, não sabe notícias.
- A qualidade depende do modelo e do hardware; memória de vídeo (VRAM)
  é o gargalo principal.

## Licença

GPL-3.0

## Conversa contínua (mãos livres)
O botão **🎧 conversa contínua** liga/desliga o modo mãos livres: ele escuta,
detecta quando você termina de falar (silêncio de ~1,3 s), transcreve, responde
falando e volta a escutar sozinho — sem clicar a cada frase. Enquanto ele fala,
o microfone fica pausado para não ouvir a própria voz. Requer o faster-whisper
instalado (passo do microfone acima). Use fone de ouvido para melhor resultado.
