import hashlib, json, os, signal, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT=Path('/data/yx6637/gemma-personalized-vista-match-20261012')
REPO=ROOT/'code'
DATA=Path('/data/yx6637/mimic-iv-new.zip')
SERVE=ROOT/'serving-env/bin/python'
HARNESS=Path('/data/yx6637/skillLearningLoop/.venv-harness/bin/python')
STUDENT='google/gemma-4-12B-it'
REV='707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7'
if '--detach' in sys.argv:
 with (ROOT/'pipeline.log').open('x') as log:
  p=subprocess.Popen([str(HARNESS),'-u',str(Path(__file__).resolve())],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 (ROOT/'process.json').write_text(json.dumps({'pid':p.pid,'started':time.time()}))
 print(p.pid)
 sys.exit()

assert 'SETUP_COMPLETE' in (ROOT/'setup.log').read_text()
if not REPO.exists():
 subprocess.run(['git','clone','--no-hardlinks','/data/yx6637/skillLearningLoop',str(REPO)],check=True)
 subprocess.run(['git','-C',str(REPO),'checkout','--detach','dcf2dabe8092891c67fd95a0cf982f96c4390a1c'],check=True)
assert not (ROOT/'preflight').exists(), 'Do not overwrite an existing experiment'
assert subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()=='dcf2dabe8092891c67fd95a0cf982f96c4390a1c'
os.chdir(REPO)
sys.path[:0]=[str(REPO/'src'),str(REPO)]
os.environ['PYTHONPATH']=str(REPO/'src')+':'+str(REPO)
from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.data.archive import sha256_file
assert sha256_file(DATA)=='c55ad01aaf9d424a582c404687730614a78a0f4155a5889b3c7108fab5fe038b'
SPLIT=REPO/'splits/confirmation400-matchedmix-seed20260924.json'
assert sha256_file(SPLIT)=='48ad15c9971ef607bd2d80a8716fa280141b3911d11043dc370bf1e05b87a24c'
(ROOT/'configs').mkdir(exist_ok=True)
for source,name,student in [('learning.toml','learning',True),('feedback-64k-unlimited.toml','reflection',True),('diagnosis-32k-probe.toml','evaluation',True),('personalized-teacher-native.toml','teacher',False)]:
 content=(REPO/'configs'/source).read_text()
 content=content.replace('../src/',str(REPO/'src')+'/')
 if student:
  content=content.replace('Qwen/Qwen3-30B-A3B-Instruct-2507-FP8',STUDENT).replace('5a5a776300a41aaa681dd7ff0106608ef2bc90db',REV)
 (ROOT/'configs'/f'{name}.toml').write_text(content)
gemma=json.loads((ROOT/'models/gemma/config.json').read_text())
assert not gemma.get('quantization_config')
assert gemma.get('dtype',gemma.get('torch_dtype'))=='bfloat16'
(ROOT/'protocol.json').write_text(json.dumps({'reference':'Vista personalized-native-20261011 seed2, ad9582f','code_commit':'dcf2dab','learning_seed':2,'scientific_changes':['student Gemma4 official BF16, native gemma4 parser','unlimited reflection steps enabled per user request'],'runtime_differences':['A6000 x86 vs GH200 ARM','separate GPUs 6/7, memory fraction .90 instead of .47 on shared GH200','vLLM .31 CUDA12.9 instead of CUDA13'],'initial_library':'empty','training_cases':250,'diagnosis_and_teacher_max_steps':20,'reflection_unlimited_steps':True,'max_tokens':4096,'reflection_context':65536,'timeout_seconds':900},indent=2))
packages=json.loads(subprocess.check_output([str(SERVE),'-c','import json,importlib.metadata as m; print(json.dumps({k:m.version(k) for k in ["vllm","torch","transformers"]}))'],text=True))

def launch(role,seed,label):
 teacher=role=='teacher'
 gpu,port=(7,20872) if teacher else (6,20871)
 used=int(subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True).strip())
 assert used<1000, f'GPU {gpu} is occupied ({used} MiB); do not interfere'
 out=ROOT/'serving'/label
 out.mkdir(parents=True,exist_ok=False)
 model='Qwen/Qwen3.8-27B-FP8' if teacher else STUDENT
 revision='017b9c7af6b5689d5dd426a76e0bc077eb5ca20a' if teacher else REV
 command=[str(SERVE),'-m','vllm.entrypoints.openai.api_server','--model',str(ROOT/'models'/('teacher' if teacher else 'gemma')),'--served-model-name',model,'--revision',revision,'--host','127.0.0.1','--port',str(port),'--tensor-parallel-size','1','--max-model-len','65536','--max-num-seqs','1','--gpu-memory-utilization','0.90','--dtype','bfloat16','--kv-cache-dtype','auto','--seed',str(seed),'--enable-auto-tool-choice','--tool-call-parser','qwen3_xml' if teacher else 'gemma4','--reasoning-parser','qwen3' if teacher else 'gemma4','--language-model-only','--default-chat-template-kwargs',json.dumps({'enable_thinking':teacher}),'--override-generation-config',json.dumps({'temperature':1.,'top_p':.95,'top_k':20}),'--compilation-config',json.dumps({'mode':0,'cudagraph_mode':'FULL_DECODE_ONLY','cudagraph_capture_sizes':[1],'max_cudagraph_capture_size':1})]
 if label.startswith('evaluation-'):
  command[command.index('--max-model-len')+1]='32768'
  command[command.index('--max-num-seqs')+1]='4'
  command[command.index('--compilation-config')+1]=json.dumps({'mode':0,'cudagraph_mode':'FULL_DECODE_ONLY','cudagraph_capture_sizes':[1,2,3,4],'max_cudagraph_capture_size':4})
 env=dict(os.environ,CUDA_VISIBLE_DEVICES=str(gpu),HF_HUB_OFFLINE='1',VLLM_USE_FLASHINFER_SAMPLER='0',VLLM_USE_DEEP_GEMM='0',OMP_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',VLLM_WORKER_MULTIPROC_METHOD='spawn',XDG_CACHE_HOME=str(ROOT/'cache'))
 with (out/'server.log').open('x') as log:
  p=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 manifest={'model_manifest':{'model':model,'revision':revision,'weights':str(ROOT/'models'/('teacher' if teacher else 'gemma'))},'servers':[{'pid':p.pid,'argv':command,'gpu_ids':str(gpu)}],'engine_seed':seed,'gpu_count':1,'replicas':1,'tensor_parallel_sizes':[1],'generation_defaults':{'temperature':1.,'top_p':.95,'top_k':20,'enable_thinking':teacher},'packages':packages,'driver':subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-gpu=name,driver_version,memory.total','--format=csv,noheader'],text=True).strip(),'started_unix':time.time()}
 (out/'serving.json').write_text(json.dumps(manifest,indent=2))
 for _ in range(360):
  if p.poll() is not None: raise RuntimeError(f'{role} exited; see {out}/server.log')
  try:
   with urllib.request.urlopen(f'http://127.0.0.1:{port}/v1/models',timeout=5) as response: payload=json.load(response)
   if model in [m['id'] for m in payload['data']]:
    (out/'ready.json').write_text(json.dumps(payload)); print(f'{label} READY',flush=True); return p,out/'serving.json'
  except (OSError,ValueError): pass
  time.sleep(5)
 raise TimeoutError(role+' readiness')

def stop(p):
 if p.poll() is None:
  os.killpg(p.pid,signal.SIGTERM)
  try: p.wait(timeout=45)
  except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL); p.wait()
 time.sleep(3)

student,sm=launch('student',2,'student-seed2')
teacher,tm=launch('teacher',2,'teacher-seed2')
base=[str(HARNESS),'-u','-m','clinical_skill_loop.experiments.learning',str(DATA),'--split',str(SPLIT),'--config',str(ROOT/'configs/learning.toml'),'--feedback-config',str(ROOT/'configs/reflection.toml'),'--endpoint','http://127.0.0.1:20871/v1','--serving-manifest',str(sm),'--teacher-config',str(ROOT/'configs/teacher.toml'),'--teacher-endpoint','http://127.0.0.1:20872/v1','--teacher-serving-manifest',str(tm)]
for name,limit in [('preflight',3),('learning-seed2-250',250)]:
 command=base+['--limit',str(limit),'--output',str(ROOT/name)]
 (ROOT/(name+'-command.json')).write_text(json.dumps(command,indent=2))
 print('Starting '+name,flush=True)
 subprocess.run(command,check=True)
 subprocess.run([str(HARNESS),'scripts/evaluation/audit_learning.py',str(ROOT/name),str(DATA),'--split',str(SPLIT)],check=True)
 audit=json.loads((ROOT/name/'audit.json').read_text())
 assert audit['training_complete'] and audit['verified_training_cases']==limit
steps=json.loads((ROOT/'learning-seed2-250/steps.json').read_text())
library=ROOT/'learning-seed2-250/skills'/f"v{steps[-1]['version_after']}"
frozen=verify_snapshot(library)
(ROOT/'frozen-final.json').write_text(json.dumps({'snapshot':str(library),'manifest':frozen,'training_cases':250},indent=2))
stop(teacher); stop(student)
evaluations=[]
for seed in (0,1):
 p,serving=launch('student',seed,f'evaluation-seed{seed}')
 out=ROOT/f'holdout-inference-seed{seed}'
 subprocess.run([str(HARNESS),'-u','-m','clinical_skill_loop.experiments.baseline',str(DATA),'--split',str(SPLIT),'--partition','holdout','--config',str(ROOT/'configs/evaluation.toml'),'--skills-snapshot',str(library),'--serving-manifest',str(serving),'--endpoints','http://127.0.0.1:20871/v1','--workers-per-endpoint','4','--output',str(out)],check=True)
 subprocess.run([str(HARNESS),'scripts/evaluation/audit.py',str(out),str(DATA),'--split',str(SPLIT)],check=True)
 assert verify_snapshot(library)==frozen
 evaluations.append({'seed':seed,'summary':json.loads((out/'summary.json').read_text())})
 stop(p)
(ROOT/'final-report.json').write_text(json.dumps(evaluations,indent=2))
print('Training and both holdout audits complete.',flush=True)
