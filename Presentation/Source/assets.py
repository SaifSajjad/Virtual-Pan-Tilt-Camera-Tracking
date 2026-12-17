import os,sys,json,csv
from pathlib import Path
os.environ['PYTHONDONTWRITEBYTECODE']='1'
ROOT=Path(r'C:\Users\jamsh\Documents\ChatGPT\RL project')
OUT=Path(__file__).resolve().parent/'assets'; OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT)); sys.dont_write_bytecode=True
import cv2,numpy as np
from environment import TrackingEnvironment
from vision import detect_ball_details
env=TrackingEnvironment('circular',900001,900)
for i in range(150):
 from improved_agent import ImprovedQLearningAgent
 if i==0: agent=ImprovedQLearningAgent.load(ROOT/'models/improved/q_seed42_alpha0.1.npz')
 env.step(agent.act(env.observation))
frame=env.frame(); d=detect_ball_details(frame)
hsv=cv2.cvtColor(frame,cv2.COLOR_BGR2HSV)
mask=cv2.inRange(hsv,np.array([0,120,80]),np.array([10,255,255]))|cv2.inRange(hsv,np.array([170,120,80]),np.array([179,255,255]))
cv2.imwrite(str(OUT/'camera.png'),frame);cv2.imwrite(str(OUT/'mask.png'),mask)
annot=frame.copy();x,y,w,h=d.bbox
cv2.rectangle(annot,(x,y),(x+w,y+h),(180,180,240),1)
cv2.drawMarker(annot,(200,150),(236,240,244),cv2.MARKER_CROSS,12,1)
cv2.circle(annot,(200,150),20,(90,90,130),1)
cv2.line(annot,(200,150),tuple(map(round,d.center)),(150,150,180),1)
cv2.imwrite(str(OUT/'detection.png'),annot)
world=env.world_frame(); cx,cy=env.camera
cv2.rectangle(world,(cx,cy),(cx+399,cy+299),(180,180,240),2)
cv2.drawMarker(world,(cx+200,cy+150),(236,240,244),cv2.MARKER_CROSS,14,1)
cv2.imwrite(str(OUT/'world.png'),world)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in (Path(__file__).parent/'fonts').glob('*.ttf'): font_manager.fontManager.addfont(str(f))
plt.rcParams.update({'font.family':'Aptos','font.size':13,'text.color':'#F4F0EC','axes.labelcolor':'#C9BDBC','xtick.color':'#C9BDBC','ytick.color':'#C9BDBC','axes.edgecolor':'#403638','axes.facecolor':'#151313','figure.facecolor':'#151313','savefig.facecolor':'#151313'})
fig,axs=plt.subplots(1,2,figsize=(13,4))
for seed,color in [(42,'#A83B43'),(123,'#C9BDBC'),(456,'#80565B')]:
 with open(ROOT/f'results/improved/train_seed{seed}.csv') as f: rows=list(csv.DictReader(f))
 for ax,key in zip(axs,['cumulative_reward','mean_error_px']):
  a=np.array([float(r[key]) for r in rows]); ax.plot(np.arange(20,len(a)+1),np.convolve(a,np.ones(20)/20,'valid'),label=f'Seed {seed}',color=color,lw=1.6)
for ax,label in zip(axs,['Original episode reward','Mean tracking error (px)']):
 ax.set_xlabel('Training episode'); ax.set_ylabel(label); ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',color='#403638',lw=.5)
axs[0].legend(frameon=False,ncol=3,fontsize=10)
fig.tight_layout(pad=1.4);fig.savefig(OUT/'learning.png',dpi=190);plt.close(fig)
with open(ROOT/'results/final_optimization/comparison_summary.csv') as f: rows=[r for r in csv.DictReader(f) if r['pattern']=='all']
json.dump(rows,open(OUT/'metrics.json','w'),indent=2)
checks={}
for p in (ROOT/'models').rglob('q_seed*alpha*.npz'):
 if 'checkpoints' not in str(p) and 'pilots' not in str(p):
  with np.load(p,allow_pickle=False) as a: checks[str(p.relative_to(ROOT))]={'shape':list(a['q'].shape),'finite':bool(np.isfinite(a['q']).all()),'alpha':float(a['alpha']),'gamma':float(a['gamma'])}
json.dump(checks,open(OUT/'models-inspected.json','w'),indent=2)
print('Generated genuine environment frames, masks, training curves and verified model metadata.')
