# 레전드 1 소환 영상을 굽는다. 크롬의 그래픽 가속으로 anime.glsl을 한 장씩 그리고 ffmpeg로 묶는다. playwright가 필요하다.
# python tools/legend-film/layers.py → python tools/legend-film/bake.py → art/staff-info/dusk_reel.mp4
# 이미 그린 장은 건너뛴다. 장면을 고쳤으면 out/frames를 지우고 다시 굽는다. 그래픽카드를 덜 쓰려면 GPU=0.44처럼 준다.
import os,time,base64,subprocess,threading,functools
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent;OUT=HERE/'out/frames';OUT.mkdir(parents=True,exist_ok=True)
W,H,SPP,FPS,COUNT=1600,1000,24,30,370
TEX=dict(paint2='out/paint2.png',depth='out/depth.png',door='door.png')
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(HERE)));threading.Thread(target=server.serve_forever,daemon=True).start()
def run():
    todo=[i for i in range(COUNT) if not (OUT/f'{i:04d}.png').exists()]
    if not todo:return True
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',headless=True,args=['--use-angle=vulkan','--ignore-gpu-blocklist','--enable-gpu']);pg=b.new_page();pg.set_default_timeout(0);pg.goto(f'http://127.0.0.1:{server.server_port}/render.html')
        for item in TEX.items():pg.evaluate('a=>texture(...a)',list(item))
        pg.evaluate('v=>{load01=v}',float(os.environ.get('GPU','1')))
        for n,i in enumerate(todo):
            f=OUT/f'{i:04d}.png';f.with_suffix('.t').write_bytes(base64.b64decode(pg.evaluate('a=>frame(...a)',['anime',i/FPS,W,H,SPP,12,i])));f.with_suffix('.t').replace(f)
            if n%30==0:print(i,'/',COUNT,flush=True)
        b.close()
    return False
for _ in range(6):
    try:
        if run():break
    except Exception as e:print('다시',str(e)[:200],flush=True);time.sleep(3)
subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-i',str(OUT/'%04d.png'),'-vf','hqdn3d=1:1:2:2,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slower','-crf','19','-maxrate','9M','-bufsize','12M','-g','30','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(HERE.parents[1]/'art/staff-info/dusk_reel.mp4')],check=True)
print('다 구웠어요')
