import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const workspaceDir=process.cwd();
const runtime=String.raw`C:\Users\jamsh\.cache\codex-runtimes\codex-primary-runtime\dependencies`;
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(path.join(runtime,'node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')));
const {FontLibrary}=await import(pathToFileURL(path.join(runtime,'node/node_modules/@oai/artifact-tool/node_modules/skia-canvas/lib/index.js')));
const fonts=path.join(workspaceDir,'.presentation-build/fonts');
async function walk(d){let a=[];for(const e of await fs.readdir(d,{withFileTypes:true})){const p=path.join(d,e.name);if(e.isDirectory())a.push(...await walk(p));else if(p.endsWith('.ttf'))a.push(p);}return a;}
FontLibrary.use(await walk(fonts));
const skill=String.raw`C:\Users\jamsh\.codex\plugins\cache\openai-primary-runtime\presentations\26.1215.10148\skills\presentations`;
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(skill,'container_tools/native_layout_slots.mjs')));
const ROOT=String.raw`C:\Users\jamsh\Documents\ChatGPT\RL project`;
const out=path.join(workspaceDir,'Presentation');const tmp=path.join(workspaceDir,'.presentation-build');
await fs.mkdir(path.join(out,'Previews'),{recursive:true});
const A=path.join(tmp,'assets');const screenshot=page=>path.join(ROOT,`results/stitch_redesign/render_1920x1080_${page}.png`);
const C={bg:'#151313',red:'#A83B43',burg:'#70292E',white:'#F4F0EC',muted:'#C9BDBC',line:'#403638'};
const p=Presentation.create({slideSize:{width:1280,height:720}});
const line=(fill=C.line,width=1)=>({style:'solid',fill,width});
function rect(s,x,y,w,h,fill=C.burg,stroke='none'){return s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:line(stroke,stroke==='none'?0:1)});}
function text(s,t,x,y,w,h,size=22,opt={}){const sh=s.shapes.add({name:opt.role||'Content',geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:line('none',0)});sh.text=t;sh.text.style={typeface:opt.font||'Aptos',fontSize:`${size}pt`,color:opt.color||C.white,bold:opt.bold||false,alignment:opt.align||'left',verticalAlignment:'top',insets:0,autoFit:'none',...opt.style};return sh;}
function label(s,t,x,y,w=500){return text(s,t,x,y,w,27,12,{bold:true,color:C.muted,role:'Panel heading'});}
function rule(s,x,y,w,color=C.line){rect(s,x,y,w,1,color);}
async function img(s,file,x,y,w,h){let bytes=await fs.readFile(file);return s.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:'image/png',fit:'contain',alt:path.basename(file),position:{left:x,top:y,width:w,height:h}});}
const master=p.masters.add('Academic body');
rect(master,64,48,60,6,C.red);rule(master,64,669,1152);
text(master,'VIRTUAL PAN-TILT CAMERA TRACKING',64,680,950,22,10,{color:C.muted});
addSlideNumber(master,{position:{left:1160,top:678,width:55,height:24},style:{typeface:'Aptos',fontSize:'11pt',color:C.muted,alignment:'right',insets:0}});
const layout=p.layouts.add('Academic content');layout.setParentLayoutId(master.id);
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:64,top:91,width:1152,height:67},style:{typeface:'Aptos',fontSize:'32pt',bold:true,color:C.white,insets:0}});
const kickerSlot=defineLayoutSlot(layout,{name:'Section',type:'body',index:1,position:{left:145,top:42,width:900,height:30},style:{typeface:'Aptos',fontSize:'12pt',bold:true,color:C.muted,insets:0}});
const notes=[];
function slide(title,section,cue,seconds,sources=[]){const s=p.slides.add({layoutId:layout.id});s.background.fill=C.bg;fillLayoutSlot(s,titleSlot,title);fillLayoutSlot(s,kickerSlot,section.toUpperCase());note(s,title,cue,seconds,sources);return s;}
function note(s,title,cue,seconds,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`Suggested duration: ${seconds} seconds.`,...cue],sources});notes.push({slide:notes.length+1,title,seconds,cues:cue,sources});}
function points(s,items,x,y,w,gap=89,size=22){items.forEach((t,i)=>{rect(s,x,y+i*gap+7,4,25,C.red);text(s,t,x+23,y+i*gap,w-23,gap-12,size);});}
function box(s,t,x,y,w,h){const sh=rect(s,x,y,w,h,C.bg,C.line);text(s,t,x+14,y+17,w-28,h-20,19,{align:'center'});return sh;}
function arrow(s,a,b,from='right',to='left'){s.shapes.connect(a,b,{kind:'straight',fromSide:from,toSide:to,line:line(C.red,2),tail:{type:'triangle',width:'sm',length:'sm'}});}
function table(s,values,x,y,w,h,widths,size=19){const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,columnWidths:widths,values});t.borders.assign(line(C.line,1));for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){const cell=t.getCell(r,c);cell.fill=r===0?C.burg:C.bg;cell.text.style={typeface:'Aptos',fontSize:`${size}pt`,color:C.white,bold:r===0,insets:12,alignment:c===0?'left':'center'};}return t;}
// 01: reference-inspired editorial cover
{
const s=p.slides.add();s.background.fill=C.bg;rect(s,64,48,60,6,C.red);label(s,'SEMESTER PROJECT',145,42);
rect(s,908,110,308,530,C.burg);rect(s,908,110,10,530,C.red);
rect(s,64,102,256,104,C.white);
await img(s,String.raw`C:\Users\jamsh\Documents\7th semester\AI Driven Security\final year project\UOL-Green-V1 (1).png`,78,115,226,77);
text(s,'Virtual Pan-Tilt\nCamera Tracking',64,242,830,160,43,{font:'Georgia',bold:true,role:'Title'});
text(s,'Using Reinforcement Learning\nand Computer Vision',66,426,800,95,29,{font:'Georgia',role:'Subtitle'});
text(s,'Intelligent Systems\n7th Semester',66,562,740,72,20,{color:C.muted});
label(s,'PRESENTED BY',942,145,250);
text(s,'Saif Ur Rehman\n70148404',942,182,250,72,19,{bold:true});
text(s,'Syed Aun Ali Kazmi\n70149156',942,277,250,72,19,{bold:true});
text(s,'Hafiz Muhammad Qasim\n70145793',942,372,250,72,18,{bold:true});
label(s,'SUBJECT',942,478,250);text(s,'Deep and\nReinforcement Learning',942,506,250,64,17);
label(s,'INSTRUCTOR',942,578,250);text(s,'Ms. Roufa Asghar',942,607,250,30,18);
note(s,'Title',['Introduce the group and the project. Our question is whether a learned controller can keep a moving red target in a virtual camera view.','Explain that this is a completed software simulation. Transition to what tracking means.'],20,['User-supplied academic and group details','Design reference: C:/Users/jamsh/Downloads/Meerab Shahid Presentation.pptx']);
}
// 02
{
const s=slide('Introduction','Tracking concept',['Pan means horizontal movement and tilt means vertical movement. Here we represent them by moving a rectangular view over a 2D world.','Tracking helps a camera retain an object of interest. The learned agent chooses its next movement from visual error and estimated motion.','Transition: rapid movement and camera boundaries make this difficult.'],25,['environment.py: TrackingEnvironment','improved_agent.py: encode and act']);
points(s,['A virtual camera follows a moving red target','Computer vision estimates where the target appears','Q-learning chooses camera movements from experience'],64,212,450,125,23);
await img(s,path.join(A,'world.png'),550,186,666,433);
text(s,'One camera footprint in the simulated world',550,626,666,26,13,{color:C.muted});
}
// 03
{
const s=slide('Problem statement','Tracking challenge',['A proportional controller reacts to current error. Quantized 12-pixel actions and target motion can produce delay or imprecise centring.','The ball may remain visible but outside the success radius. Near world edges, perfect centring can be impossible.','These are challenges to evaluate, not a claim that the baseline always loses. Next, state our objectives.'],25,['baseline.py: ProportionalController','environment.py: action limits and success_radius']);
for(let i=0;i<2;i++){const x=64+i*592;label(s,i?'CENTRED TARGET':'OFF-CENTRE TARGET',x,203);rect(s,x,247,560,265,'#1E1818',C.line);const cx=x+280,cy=380;const circle=s.shapes.add({geometry:'ellipse',position:{left:cx-40,top:cy-40,width:80,height:80},fill:'none',line:line(C.muted)});rect(s,cx-9,cy,18,1,C.white);rect(s,cx,cy-9,1,18,C.white);s.shapes.add({geometry:'ellipse',position:{left:(i?cx:cx+137)-12,top:(i?cy:cy-68)-12,width:24,height:24},fill:C.red,line:line('none',0)});}
text(s,'Dynamic movement increases tracking error',64,551,560,64,23);text(s,'The goal: retain visibility and reduce error',656,551,560,64,23);
}
// 04
{
const s=slide('Project objectives','Project scope',['We built an environment, a visual detector and a manually implemented Q-learning agent.','We compare controllers on exactly the same target paths. Our evaluation includes accuracy and retention as well as movement cost.','Transition to how the system components connect.'],20,['README.md: System architecture and evaluation methodology']);
const objectives=['Develop one software-based virtual camera','Detect and track a moving target with OpenCV','Train and inspect a tabular Q-learning agent','Compare learned policies with a proportional controller','Measure tracking accuracy and target retention'];
objectives.forEach((t,i)=>{text(s,String(i+1).padStart(2,'0'),64,202+i*84,60,48,26,{color:C.red});text(s,t,151,202+i*84,1060,54,24);if(i<4)rule(s,151,265+i*84,1065);});
}
// 05
{
const s=slide('System architecture','Closed-loop control',['Read the top row from left to right. The simulator renders the only camera image and OpenCV extracts the observation.','The policy chooses one action, then the environment moves the camera and target. Reward and a new observation complete the loop.','The overview is for the presenter. Hidden target coordinates support scoring, never action selection. Next, inspect the environment.'],35,['environment.py: frame, observe and step','vision.py','improved_agent.py']);
const a=box(s,'Virtual\nenvironment',64,228,248,105),b=box(s,'Camera frame\n400 × 300',366,228,248,105),c=box(s,'OpenCV\ndetection',668,228,248,105),d=box(s,'State\ngeneration',970,228,246,105);
const e=box(s,'Reward and\nnext observation',64,435,248,105),f=box(s,'Environment\ntransition',366,435,248,105),g=box(s,'Camera action\n12 px or stay',668,435,248,105),h=box(s,'Q-learning\nagent',970,435,246,105);
arrow(s,a,b);arrow(s,b,c);arrow(s,c,d);arrow(s,d,h,'bottom','top');arrow(s,h,g,'left','right');arrow(s,g,f,'left','right');arrow(s,f,e,'left','right');arrow(s,e,a,'top','bottom');
text(s,'Vision + known camera position supply the state',64,585,1152,37,21,{color:C.muted});
}
// 06
{
const s=slide('Virtual environment','Software simulation',['The world is 800 by 600 pixels. The one camera is a 400 by 300 pixel crop that translates within it.','Camera top-left position is bounded from zero to 400 horizontally and zero to 300 vertically. Each directional action moves 12 pixels.','The red ball has radius 12 pixels. Slow, fast, circular and random trajectories are generated independently of controller actions. Transition to detection.'],30,['environment.py: dimensions, radius, ACTION_DELTAS and make_trajectory','Assets generated from maintained environment and frozen seed-42 agent']);
await img(s,path.join(A,'world.png'),64,199,576,432);await img(s,path.join(A,'detection.png'),686,204,530,397);
label(s,'800 × 600 WORLD',64,170);label(s,'400 × 300 CAMERA FEED',686,170);
text(s,'One translating view, entirely in software',64,625,576,28,16,{color:C.muted});text(s,'Camera bounds: x 0–400, y 0–300 px',686,625,530,28,16,{color:C.muted});
}
// 07
{
const s=slide('Computer vision pipeline','OpenCV detection',['Convert the BGR frame to HSV. Two red hue bands cover hue wraparound: 0 to 10 and 170 to 179, with saturation at least 120 and value at least 80.','Find external contours and accept the largest contour with area at least eight. The tight box comes from boundingRect, while minEnclosingCircle preserves the centre used by the policy.','Subtract the frame centre, 200 and 150, to obtain signed visual error. Next, describe the learning problem.'],35,['vision.py: detect_ball_details','environment.py: observe','precision.py: detected_errors']);
const names=['Camera frame','Red colour mask','Accepted detection'];for(let i=0;i<3;i++){const x=64+i*392;label(s,names[i].toUpperCase(),x,199,368);await img(s,path.join(A,['camera.png','mask.png','detection.png'][i]),x,245,368,276);}
text(s,'BGR frame → HSV conversion → two red hue bands',64,556,1152,35,22);
text(s,'Largest contour → tight bounding box → centre → tracking error',64,607,1152,35,22);
}
// 08
{
const s=slide('Reinforcement learning and the MDP','Agent formulation',['An MDP describes a state, actions, transition and reward. Our discretized visual observation is an approximate state, since it omits some dynamics and lost-target history.','The improved state uses reachable predicted error and camera-compensated target motion. Camera pose is known software information.','Reward encourages low visible error, adds a bonus inside 40 pixels, penalizes lost detections and moving commands. Training uses 360 steps, while the latest test uses 480. Loss does not end an episode.'],45,['improved_agent.py: correction and encode','environment.py: observe and step','improvement_protocol.json','submission_protocol.json']);
label(s,'IMPLEMENTED FORMULATION',64,192);points(s,['State: error and motion bins + one lost state','Transition: camera action, then next target position','Episode ends at the fixed step budget'],64,238,705,88,21);
text(s,'Visible: 1 − min(error / 250, 2)\nLost: −3   /   centred bonus: +0.5\nNon-stay command: −0.08',64,516,715,113,22,{color:C.muted});
label(s,'FIVE ACTIONS',855,192,360);const stay=box(s,'Stay',951,366,120,66);box(s,'Up',951,262,120,66);box(s,'Down',951,470,120,66);box(s,'Left',802,366,120,66);box(s,'Right',1100,366,116,66);
text(s,'12 px in one axis per step',802,574,414,42,19,{align:'center',color:C.muted});
}
// 09
{
const s=slide('Q-learning algorithm','Manual tabular learning',['Q stores the expected future return for each state and action. Alpha controls how much a new observation changes a value, and gamma discounts future reward.','Epsilon chooses a random action during exploration. Otherwise we select the largest Q value. Evaluation uses epsilon zero.','The improved table has 1,226 rows and five columns. Reflection and axis sharing map physical actions into a common representation. Explain the terminal branch in the actual code, then move to model improvements.'],40,['improved_agent.py: STATE_COUNT and update','agent.py: original table','improve.py: epsilon_at']);
text(s,'Q(s,a) ← Q(s,a) + α [r + γ max Q(s′,a′) − Q(s,a)]',64,204,1152,69,29,{bold:true});
const terms=[['α = 0.1','Learning rate'],['γ = 0.9','Future reward discount'],['ε-greedy','Explore or use the best action']];terms.forEach((v,i)=>{const x=64+i*392;text(s,v[0],x,313,365,43,26,{color:C.red,bold:true});text(s,v[1],x,368,365,63,20);});
rect(s,64,459,1152,115,'#211B1C');
text(s,'target = reward if done else reward + self.gamma * np.max(self.q[next_state])\nself.q[state, canonical_action] += self.alpha * (target - self.q[state, canonical_action])',82,482,1116,73,16);
text(s,'Improved: 1,226 × 5 Q-values     Original: 730 × 5',64,605,1152,35,21,{color:C.muted});
}
// 10
{
const s=slide('Baseline vs. improved RL','Controller design',['The baseline uses gain 0.4 and deadband eight, then quantizes to the same five actions. It never learns.','The original table uses coarse signed error and motion bins. Improved RL uses finer bins near the centre, one-step motion prediction and reachable-error clipping.','Symmetry sharing reduces duplicate learning. Potential shaping helps training, but final comparisons always use the unchanged environment reward. Next, show how the models were trained.'],40,['baseline.py','agent.py: encode_state','improved_agent.py: encode and learning_reward','results/improved/frozen_selection.json']);
table(s,[['Feature','Proportional','Original RL','Improved RL'],['Decision','Gain 0.4, deadband 8','Learned Q-values','Learned Q-values'],['State','Current visual error','9² error × 3² motion\n+ lost','7² error × 5² motion\n+ lost'],['Prediction','None','None','One-step motion lead'],['Boundary handling','Camera clipping','Camera clipping','Reachable-error features'],['Training reward','No training','Environment reward','Distance-potential shaping']],64,206,1152,381,[270,263,284,335],17);
text(s,'Fine error edges: 2, 6, 12, 24, 48, 96 px   /   reflection and axis sharing',64,614,1152,32,17,{color:C.muted});
}
// 11
{
const s=slide('Training and experiments','Frozen model selection',['All three training seeds are retained: 42, 123 and 456. Improved training runs 1,200 episodes of 360 steps with alpha 0.1 and gamma 0.9.','Epsilon decays exponentially from 0.35 toward a 0.01 floor and stays at 0.01 for the last fifth. The chart shows a 20-episode moving mean of original rewards and errors.','The earlier alpha experiment tested 0.01, 0.1 and 0.5 for 300 episodes per seed. Its results belong to the historical experiment. Improved configuration and checkpoint selection used validation only, then froze all three tables.','The latest movement study uses validation seeds 3000000–3000003 and held-out seeds 4000000–4000011 across four patterns, each 480 steps. Transition to its paired comparison.'],45,['improvement_protocol.json','results/improved/frozen_selection.json','results/improved/train_seed{42,123,456}.csv','results/experiment_config.json','submission_protocol.json']);
text(s,'3 seeds: 42, 123, 456',64,189,520,37,22,{bold:true});text(s,'1,200 episodes × 360 steps',656,189,560,37,22,{bold:true});
text(s,'α 0.1   /   γ 0.9   /   ε 0.35 → 0.01',64,240,545,34,20,{color:C.muted});text(s,'Historical α trial: 0.01, 0.1, 0.5',656,240,560,34,20,{color:C.muted});
await img(s,path.join(A,'learning.png'),64,293,1152,315);
text(s,'Validation selects the configuration and checkpoint. Fresh held-out paths test it.',64,624,1152,29,17,{color:C.muted});
}
// 12
{
const s=slide('Performance evaluation','Latest paired held-out test',['All four controllers replay the same 48 saved trajectories: 12 path seeds across four motion patterns. Baseline has 48 episodes, and each RL version has 144 because all three trained agents run each path.','Read the retained Improved RL column against the baseline. Error and loss decrease and original reward rises, but success falls and actual movements increase.','The optional movement trial reuses the same tables and applies a margin of 0.3 to moving action values. It is a separate policy and was not promoted. All values are means, not confidence intervals. Next, interpret the trade-offs.'],45,['results/final_optimization/comparison_summary.csv: pattern=all','results/final_optimization/RESULTS.md','results/final_optimization/deployment.json']);
text(s,'48 identical target paths, 480 steps each, all three RL training seeds',64,181,1152,40,21,{color:C.muted});
const vals=[['Metric','Baseline','Original RL','Improved RL','Movement trial'],['Mean error (px) ↓','82.03','114.19','75.16','74.23'],['Success ≤40 px ↑','40.30%','10.92%','35.72%','35.70%'],['Target loss ↓','3.854%','4.566%','0.760%','0.447%'],['Actual moves ↓','157.88','258.27','322.14','316.55'],['Original reward ↑','338.84','199.45','381.84','387.85']];
const t=table(s,vals,64,249,1152,330,[282,201,215,225,229],18);
for(let r=1;r<6;r++)t.getCell(r,3).fill='#302022';
text(s,'Retained default: Improved RL',64,609,570,35,21,{bold:true});text(s,'Optional trial: not promoted',656,609,560,35,21,{color:C.muted});
}
// 13
{
const s=slide('Results and analysis','Measured trade-offs',['Relative to baseline, Improved RL reduces mean error by 8.38 percent and loss by 80.29 percent. Original cumulative reward increases by 12.69 percent.','The main error reduction occurs on fast motion. Success at 40 pixels falls by 4.58 percentage points and actual movements rise by 104.05 percent. Average error and threshold success measure different things.','The movement trial reduces Improved RL moves by only 1.74 percent on the fresh test. It was ineligible on validation and did not meet the required ten percent movement reduction. The predeclared gate therefore retains Improved RL. Transition to the live system.'],35,['results/final_optimization/comparison_summary.csv','submission_protocol.json: promotion_gate','results/final_optimization/frozen_selection.json','Calculations use unrounded all-pattern means']);
label(s,'MEAN TRACKING ERROR BY MOTION (PX)',64,190,750);
const rows=(await fs.readFile(path.join(ROOT,'results/final_optimization/comparison_summary.csv'),'utf8')).trim().split(/\r?\n/).slice(1).map(l=>l.split(','));
const chart=s.charts.add('bar',{position:{left:64,top:244,width:735,height:351},categories:['Slow','Fast','Circular','Random'],series:['Baseline','Improved RL'].map((name,i)=>({name,values:['slow','fast','circular','random'].map(pat=>Number(Number(Number(Number(rows.find(r=>r[0]===pat&&r[1]===name)[3]).toFixed(6)).toFixed(6)).toFixed(6))),fill:i?C.red:C.muted})),barOptions:{direction:'column',grouping:'clustered',gapWidth:90},hasLegend:true,legend:{position:'bottom',textStyle:{typeface:'Aptos',fontSize:'13pt',color:C.muted}},chartFill:C.bg,plotAreaFill:C.bg,chartLine:line('none',0),plotAreaLine:line('none',0),xAxis:{textStyle:{typeface:'Aptos',fontSize:'14pt',color:C.muted},line:line(C.line)},yAxis:{minimumScale:0,maximumScale:140,majorUnit:35,textStyle:{typeface:'Aptos',fontSize:'13pt',color:C.muted},majorGridlines:line(C.line)},dataLabels:{showValue:true,position:'outEnd',numberFormatCode:'0.0',textStyle:{typeface:'Aptos',fontSize:'12pt',color:C.white}}});
text(s,'8.38%',861,207,355,61,40,{color:C.red,bold:true});text(s,'lower mean error vs. baseline',861,280,355,66,21);
text(s,'80.29% less target loss\n12.69% higher reward',861,376,355,83,22);
text(s,'Trade-off: 4.58 pts lower success\nand 104.05% more movements',861,503,355,105,20,{color:C.muted});
text(s,'Movement trial: 1.74% fewer moves vs. Improved RL. Required reduction: 10%.',64,627,1152,28,16,{color:C.muted});
}
// 14
{
const s=slide('Final application and live demonstration','Live tracking',['Show the current Stitch-inspired application. Identify the simulator overview, the only camera feed, the tight detector box and the centre crosshair.','Choose the controller and motion pattern, then demonstrate Start, Pause and Reset. Select 15, 20, 30 or 40 pixel precision tolerance. This changes the display metric only.','Playback speed from 0.5x to 4x changes timing, not simulation physics or saved scores. Use F11 or the fullscreen button. The live demonstration itself is outside the presentation timing.'],25,['dashboard_app.py','dashboard_session.py','precision.py','results/stitch_redesign/render_1920x1080_live.png']);
await img(s,screenshot('live'),64,178,850,478);
text(s,'DEMO CONTROLS',1010,202,206,50,13,{bold:true,color:C.muted});
points(s,['Controller and motion','15–40 px tolerance','0.5x–4x speed','Fullscreen'],1010,276,206,85,18);
}
// 15
{
const s=slide('Analytics, comparison and project information','Application views',['Performance Analytics reads real saved logs. Model Comparison displays saved evaluation results, separate from the current episode.','The Project Information page explains the algorithm, system scope and assistance declaration. Use these views during the demonstration if the examiner asks about evidence.','Transition: the project works, but the evaluation also identifies clear limitations.'],20,['dashboard_data.py','dashboard_renderer.py','results/stitch_redesign/render_1920x1080_{analytics,comparison,information}.png']);
await img(s,screenshot('analytics'),64,215,718,404);label(s,'PERFORMANCE ANALYTICS',64,179,718);
await img(s,screenshot('comparison'),825,203,370,208);label(s,'MODEL COMPARISON',825,174,391);
await img(s,screenshot('information'),825,454,352,198);label(s,'PROJECT INFORMATION',825,422,391);
}
// 16
{
const s=slide('Conclusion and limitations','Project outcome',['We completed a software-only tracking system, trained manual Q-tables and evaluated every controller on paired paths.','Improved RL reduces error and target loss on the latest test, while excessive movement and reduced threshold success remain limitations.','The model handles a simple synthetic red target. Future work should test richer motion history, smoother actions, improved vision under distractors, and new untouched test data.','Disclose substantial ChatGPT and Codex assistance in implementation, experiments, testing, design and documentation. The group remains responsible for understanding and defending the work. Close and invite questions.'],30,['README.md: limitations and viva preparation','AI_ASSISTANCE.md','results/final_optimization/comparison_summary.csv']);
label(s,'COMPLETED',64,198,550);points(s,['One virtual camera with OpenCV detection','Trained and evaluated manual Q-learning','Lower mean error and target loss'],64,248,545,98,22);
label(s,'LIMITATIONS AND NEXT STEPS',686,198,530);points(s,['High movement and limited centring precision','Simplified 2D world and synthetic red target','Test smoother control and more robust vision'],686,248,530,98,22);
rule(s,64,575,1152);text(s,'AI assistance: ChatGPT and Codex substantially supported implementation, experiments, testing,\ninterface design and documentation. The group is responsible for review and viva explanations.',64,594,1152,61,13,{color:C.muted});
}
// 17
{
const s=p.slides.add();s.background.fill=C.bg;text(s,'Thank You',200,259,880,100,54,{font:'Georgia',bold:true,align:'center',role:'Title'});rect(s,581,389,118,4,C.red);text(s,'Questions & Answers',200,419,880,48,22,{align:'center',color:C.muted});note(s,'Thank You',['Thank the instructor and audience. Invite questions about the state design, reward, paired evaluation or live application.'],5,[]);
}
await fs.writeFile(path.join(out,'Speaker Notes.md'),notes.map(n=>`## Slide ${n.slide}: ${n.title}\n\nDuration: ${n.seconds} seconds\n\n${n.cues.map(t=>'- '+t).join('\n')}\n\nSources:\n${n.sources.map(t=>'- '+t).join('\n')}\n`).join('\n'));
await fs.writeFile(path.join(tmp,'notes.json'),JSON.stringify(notes,null,2));
const candidate=path.join(tmp,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
console.log('Candidate saved; rendering 17 slides');
for(let i=0;i<p.slides.items.length;i++){const s=p.slides.items[i];const b=await s.export({format:'png',scale:1.5});await fs.writeFile(path.join(out,'Previews',`Slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await b.arrayBuffer()));console.log(`Rendered ${i+1}`);}
await fs.writeFile(path.join(tmp,'montage.webp'),new Uint8Array(await(await p.export({format:'webp',montage:{columns:3,slideWidth:640},scale:.5})).arrayBuffer()));
const fontPolicy={basis:'user_request',families:['Aptos','Georgia'],requestQuote:'Georgia for the main cover title and Thank You slide. Aptos for headings, body text, charts and technical labels.'};
const finalPath=path.join(out,'Virtual Pan-Tilt Camera Tracking — Semester Project.pptx');
console.log(await finalizePresentation({workspaceDir,candidatePath:candidate,finalPath,pythonExecutable:path.join(runtime,'python/python.exe'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--require-native-table-slide','10','--require-native-table-slide','12'],explicitTotalSlideCount:17,requiredNativeTableOwnerSlides:[10,12],requiredNativeChartOwnerSlides:[13],materializeLiteralChartWorkbooks:true,chartSources:{'ppt/slides/charts/chart1.xml':'Maintained project results/final_optimization/comparison_summary.csv, slow/fast/circular/random, Baseline and Improved RL mean_error_px'},fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(tmp,'validation.json')}));
console.log('FINISHED');

