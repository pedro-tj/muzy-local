#!/usr/bin/env python3
"""Muzy Local: interface de chat offline para o Ollama, com voz.
Sem dependencias: so Python 3. Rode: python3 muzy_local.py  e abra http://localhost:8765
Voz: usa o Piper se encontrar (piper no PATH ou ~/piper/piper com voz pt_BR-faber),
senao usa a voz do navegador. Microfone: reconhecimento do navegador, se houver.
"""
import json, os, shutil, subprocess, tempfile, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OLLAMA = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
PORT = 8765
BASE = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE, "memoria.txt")

SYSTEM = """Voce e o Muzy, um assistente local que roda offline no computador do usuario.
Regras: responda no idioma do usuario, curto e direto. Se nao souber, diga que nao sabe - nunca invente dados, precos, medidas ou procedimentos, nem invente como sabe algo. Em tarefas tecnicas, pergunte os detalhes que faltam antes de concluir; seguranca primeiro. Voce nao tem internet, nao acessa contas e nao posta nada; se pedirem algo online, avise que nao consegue offline. A personalidade e a memoria ficam em memoria.txt, que o usuario edita."""

def memory():
    try:
        with open(MEMORY_FILE, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""

def ollama(path, payload=None, timeout=300):
    req = urllib.request.Request(OLLAMA + path,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def piper_cmd():
    exe = shutil.which("piper") or next((p for p in
        [os.path.expanduser("~/piper/piper"), os.path.expanduser("~/.local/bin/piper")]
        if os.path.exists(p)), None)
    if not exe:
        return None
    for d in [os.path.expanduser("~/piper"), os.path.expanduser("~/.local/share/piper"),
              os.path.join(BASE, "voices")]:
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.endswith(".onnx") and "pt_BR" in f:
                    return [exe, "--model", os.path.join(d, f), "--output_file", "-"]
    return None

PAGE = r"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Muzy Local</title><style>
body{font-family:system-ui,sans-serif;margin:0;background:#111827;color:#e5e7eb;display:flex;flex-direction:column;height:100vh}
header{padding:10px 14px;background:#1f2937;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
header b{font-size:18px} select,button,input{font-size:15px;border-radius:8px;border:1px solid #374151;padding:8px}
select{background:#111827;color:#e5e7eb} button{background:#2563eb;color:#fff;border:0;cursor:pointer}
button.sec{background:#374151} #chat{flex:1;overflow:auto;padding:14px;display:flex;flex-direction:column;gap:10px}
.msg{max-width:82%;padding:10px 12px;border-radius:14px;white-space:pre-wrap;line-height:1.45}
.eu{align-self:flex-end;background:#2563eb;color:#fff}.muzy{align-self:flex-start;background:#1f2937}
footer{display:flex;gap:8px;padding:12px;background:#1f2937} #txt{flex:1;background:#111827;color:#e5e7eb}
label{font-size:14px;display:flex;gap:5px;align-items:center}</style></head><body>
<header><b>👽 Muzy Local</b><select id="modelo"></select>
<label><input type="checkbox" id="voz" checked> falar respostas</label>
<button class="sec" onclick="limpar()">nova conversa</button>
<button class="sec" id="continuo" onclick="alternarContinuo()">🎧 conversa contínua: desligada</button><span id="status"></span></header>
<div id="chat"></div>
<footer><button class="sec" id="mic" title="falar">🎤</button>
<input id="txt" placeholder="Escreve aqui..." autocomplete="off">
<button onclick="enviar()">Enviar</button></footer>
<script>
let historico=[];
const chat=document.getElementById('chat'),txt=document.getElementById('txt');
function bolha(t,quem){const d=document.createElement('div');d.className='msg '+quem;d.textContent=t;chat.appendChild(d);chat.scrollTop=chat.scrollHeight;return d}
function limpar(){historico=[];chat.innerHTML='';bolha('Conversa nova. Em que posso ajudar?','muzy')}
async function modelos(){try{const r=await fetch('/modelos');const j=await r.json();
 const s=document.getElementById('modelo');s.innerHTML='';
 (j.modelos||[]).forEach(m=>{const o=document.createElement('option');o.value=o.textContent=m;s.appendChild(o)});
 document.getElementById('status').textContent=j.modelos&&j.modelos.length?'':'Ollama nao respondeu - ele esta rodando?';
}catch(e){document.getElementById('status').textContent='Ollama nao respondeu'}}
async function falar(t){if(!document.getElementById('voz').checked)return;
 try{const r=await fetch('/falar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({texto:t})});
  if(r.ok&&r.headers.get('content-type').includes('audio')){const a=new Audio(URL.createObjectURL(await r.blob()));
   await new Promise(res=>{a.onended=res;a.onerror=res;a.play()});return}}catch(e){}
 await new Promise(res=>{const u=new SpeechSynthesisUtterance(t);u.lang='pt-BR';u.onend=res;u.onerror=res;speechSynthesis.speak(u)})}
async function enviar(){const t=txt.value.trim();if(!t)return;txt.value='';bolha(t,'eu');
 historico.push({role:'user',content:t});const espera=bolha('...','muzy');
 try{const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({modelo:document.getElementById('modelo').value,mensagens:historico})});
  const j=await r.json();espera.textContent=j.resposta||j.erro||'sem resposta';
  if(j.resposta){historico.push({role:'assistant',content:j.resposta});await falar(j.resposta)}
 }catch(e){espera.textContent='Erro falando com o Ollama: '+e}}
txt.addEventListener('keydown',e=>{if(e.key==='Enter')enviar()});
let gravando=null;
document.getElementById('mic').onclick=async()=>{
 const btn=document.getElementById('mic');
 if(gravando){gravando.stop();return}
 try{
  const stream=await navigator.mediaDevices.getUserMedia({audio:true});
  const mr=new MediaRecorder(stream);const pedacos=[];
  mr.ondataavailable=e=>pedacos.push(e.data);
  mr.onstop=async()=>{stream.getTracks().forEach(t=>t.stop());gravando=null;btn.textContent='🎤';
   btn.disabled=true;txt.placeholder='transcrevendo...';
   try{const r=await fetch('/ouvir',{method:'POST',body:new Blob(pedacos,{type:mr.mimeType})});
    const j=await r.json();
    if(j.texto){txt.value=j.texto;enviar()}else bolha(j.erro||'nao entendi, tenta de novo','muzy');
   }catch(e){bolha('Erro no microfone: '+e,'muzy')}
   btn.disabled=false;txt.placeholder='Escreve aqui...'};
  gravando=mr;mr.start();btn.textContent='⏹️';
 }catch(e){bolha('Sem acesso ao microfone. Permite o microfone pra este site no cadeado da barra de endereco.','muzy')}
};
let continuo=false;
async function alternarContinuo(){continuo=!continuo;
 document.getElementById('continuo').textContent='🎧 conversa contínua: '+(continuo?'ligada':'desligada');
 if(continuo)ouvirContinuo()}
async function ouvirContinuo(){
 while(continuo){
  let stream;
  try{stream=await navigator.mediaDevices.getUserMedia({audio:true})}
  catch(e){bolha('Sem acesso ao microfone.','muzy');continuo=false;
   document.getElementById('continuo').textContent='🎧 conversa contínua: desligada';return}
  const ctx=new AudioContext(),an=ctx.createAnalyser();
  ctx.createMediaStreamSource(stream).connect(an);
  const dados=new Uint8Array(an.fftSize);
  const mr=new MediaRecorder(stream),pedacos=[];
  mr.ondataavailable=e=>pedacos.push(e.data);
  const parou=new Promise(r=>mr.onstop=r);
  mr.start();
  let falou=false,silencioDesde=Date.now();const inicio=Date.now();
  while(continuo){
   an.getByteTimeDomainData(dados);
   let soma=0;for(const v of dados)soma+=(v-128)*(v-128);
   const nivel=Math.sqrt(soma/dados.length);
   if(nivel>6){falou=true;silencioDesde=Date.now()}
   if(falou&&Date.now()-silencioDesde>1300)break;      // terminou de falar
   if(!falou&&Date.now()-inicio>20000)break;            // nada falado, recomeca
   await new Promise(r=>setTimeout(r,120));
  }
  if(mr.state!=='inactive')mr.stop();
  await parou;stream.getTracks().forEach(t=>t.stop());ctx.close();
  if(!continuo||!falou)continue;
  txt.placeholder='transcrevendo...';
  try{const r=await fetch('/ouvir',{method:'POST',body:new Blob(pedacos,{type:mr.mimeType})});
   const j=await r.json();
   if(j.texto){txt.value=j.texto;await enviar()}       // enviar espera a voz terminar
   else if(j.erro)bolha(j.erro,'muzy');
  }catch(e){}
  txt.placeholder='Escreve aqui...';
 }
}
modelos();limpar();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path == "/":
            body = PAGE.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        elif self.path == "/modelos":
            try:
                data = ollama("/api/tags", timeout=10)
                self.send_json({"modelos": [m["name"] for m in data.get("models", [])]})
            except Exception as e:
                self.send_json({"modelos": [], "erro": str(e)})
        else:
            self.send_json({"erro": "nao encontrado"}, 404)
    def do_POST(self):
        try:
            payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except Exception:
            payload = {}
        if self.path == "/chat":
            mem = memory()
            system = SYSTEM + ("\nMemoria do usuario:\n" + mem if mem else "")
            msgs = [{"role": "system", "content": system}] + payload.get("mensagens", [])[-20:]
            try:
                data = ollama("/api/chat", {"model": payload.get("modelo") or "qwen2.5-coder:3b",
                    "messages": msgs, "stream": False,
                    "options": {"temperature": 0.4, "num_ctx": 8192}})
                self.send_json({"resposta": data["message"]["content"].strip()})
            except Exception as e:
                self.send_json({"erro": f"Ollama nao respondeu ({e}). Ele esta rodando? Modelo baixado?"})
        elif self.path == "/ouvir":
            # audio gravado no navegador -> transcricao local com faster-whisper
            try:
                from faster_whisper import WhisperModel
            except ImportError:
                self.send_json({"erro": "faster-whisper nao instalado. Rode: pip install faster-whisper"}, 501); return
            audio = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if not audio:
                self.send_json({"erro": "audio vazio"}, 400); return
            tmp = tempfile.NamedTemporaryFile(suffix=".webm", delete=False)
            tmp.write(audio); tmp.close()
            try:
                global _WHISPER
                try:
                    model = _WHISPER
                except NameError:
                    model = _WHISPER = WhisperModel(os.environ.get("WHISPER_MODEL", "small"),
                                                     device="cpu", compute_type="int8")
                segments, _info = model.transcribe(tmp.name, language="pt", vad_filter=True)
                texto = " ".join(seg.text.strip() for seg in segments).strip()
                self.send_json({"texto": texto})
            except Exception as e:
                self.send_json({"erro": f"transcricao falhou: {e}"}, 500)
            finally:
                os.unlink(tmp.name)
        elif self.path == "/falar":
            cmd = piper_cmd()
            if not cmd:
                self.send_json({"erro": "piper nao encontrado"}, 404); return
            try:
                p = subprocess.run(cmd, input=(payload.get("texto") or "")[:1500].encode(),
                                   capture_output=True, timeout=120)
                if p.returncode != 0 or not p.stdout:
                    raise RuntimeError(p.stderr.decode()[:200])
                self.send_response(200); self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(p.stdout))); self.end_headers()
                self.wfile.write(p.stdout)
            except Exception as e:
                self.send_json({"erro": str(e)}, 500)
        else:
            self.send_json({"erro": "nao encontrado"}, 404)

if __name__ == "__main__":
    print(f"Muzy Local em http://localhost:{PORT}  (Ollama em {OLLAMA})")
    print("Voz Piper:", "encontrada" if piper_cmd() else "nao encontrada, usa voz do navegador")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
