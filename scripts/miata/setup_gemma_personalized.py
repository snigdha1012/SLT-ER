import os,sys,subprocess,json,time
from pathlib import Path
ROOT=Path('/data/yx6637/gemma-personalized-vista-match-20261012')
if '--detach' in sys.argv:
 ROOT.mkdir(exist_ok=True)
 with (ROOT/'setup.log').open('a') as log:
  p=subprocess.Popen([sys.executable,'-u',str(Path(__file__).resolve())],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 print(p.pid)
 sys.exit()
from huggingface_hub import snapshot_download
for model,revision,name in [('google/gemma-4-12B-it','707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7','gemma'),('Qwen/Qwen3.8-27B-FP8','017b9c7af6b5689d5dd426a76e0bc077eb5ca20a','teacher')]:
 print('Downloading '+model,flush=True)
 snapshot_download(model,revision=revision,local_dir=str(ROOT/'models'/name),max_workers=4)
 print('Downloaded '+model,flush=True)
subprocess.run([sys.executable,'-m','venv',str(ROOT/'serving-env')],check=True)
subprocess.run([str(ROOT/'serving-env/bin/python'),'-m','pip','install','https://github.com/vllm-project/vllm/releases/download/v0.31.0/vllm-0.31.0%2Bcu129-cp38-abi3-manylinux_2_28_x86_64.whl','--extra-index-url','https://download.pytorch.org/whl/cu129'],check=True)
subprocess.run([str(ROOT/'serving-env/bin/python'),'-m','pip','install','--force-reinstall','--no-deps','torchcodec==0.16.0+cu129','--index-url','https://download.pytorch.org/whl/cu129'],check=True)
print('SETUP_COMPLETE',flush=True)
