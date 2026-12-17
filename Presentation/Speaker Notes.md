## Slide 1: Title

Duration: 20 seconds

- Introduce the group and the project. Our question is whether a learned controller can keep a moving red target in a virtual camera view.
- Explain that this is a completed software simulation. Transition to what tracking means.

Sources:
- User-supplied academic and group details
- Design reference: C:/Users/jamsh/Downloads/Meerab Shahid Presentation.pptx

## Slide 2: Introduction

Duration: 25 seconds

- Pan means horizontal movement and tilt means vertical movement. Here we represent them by moving a rectangular view over a 2D world.
- Tracking helps a camera retain an object of interest. The learned agent chooses its next movement from visual error and estimated motion.
- Transition: rapid movement and camera boundaries make this difficult.

Sources:
- environment.py: TrackingEnvironment
- improved_agent.py: encode and act

## Slide 3: Problem statement

Duration: 25 seconds

- A proportional controller reacts to current error. Quantized 12-pixel actions and target motion can produce delay or imprecise centring.
- The ball may remain visible but outside the success radius. Near world edges, perfect centring can be impossible.
- These are challenges to evaluate, not a claim that the baseline always loses. Next, state our objectives.

Sources:
- baseline.py: ProportionalController
- environment.py: action limits and success_radius

## Slide 4: Project objectives

Duration: 20 seconds

- We built an environment, a visual detector and a manually implemented Q-learning agent.
- We compare controllers on exactly the same target paths. Our evaluation includes accuracy and retention as well as movement cost.
- Transition to how the system components connect.

Sources:
- README.md: System architecture and evaluation methodology

## Slide 5: System architecture

Duration: 35 seconds

- Read the top row from left to right. The simulator renders the only camera image and OpenCV extracts the observation.
- The policy chooses one action, then the environment moves the camera and target. Reward and a new observation complete the loop.
- The overview is for the presenter. Hidden target coordinates support scoring, never action selection. Next, inspect the environment.

Sources:
- environment.py: frame, observe and step
- vision.py
- improved_agent.py

## Slide 6: Virtual environment

Duration: 30 seconds

- The world is 800 by 600 pixels. The one camera is a 400 by 300 pixel crop that translates within it.
- Camera top-left position is bounded from zero to 400 horizontally and zero to 300 vertically. Each directional action moves 12 pixels.
- The red ball has radius 12 pixels. Slow, fast, circular and random trajectories are generated independently of controller actions. Transition to detection.

Sources:
- environment.py: dimensions, radius, ACTION_DELTAS and make_trajectory
- Assets generated from maintained environment and frozen seed-42 agent

## Slide 7: Computer vision pipeline

Duration: 35 seconds

- Convert the BGR frame to HSV. Two red hue bands cover hue wraparound: 0 to 10 and 170 to 179, with saturation at least 120 and value at least 80.
- Find external contours and accept the largest contour with area at least eight. The tight box comes from boundingRect, while minEnclosingCircle preserves the centre used by the policy.
- Subtract the frame centre, 200 and 150, to obtain signed visual error. Next, describe the learning problem.

Sources:
- vision.py: detect_ball_details
- environment.py: observe
- precision.py: detected_errors

## Slide 8: Reinforcement learning and the MDP

Duration: 45 seconds

- An MDP describes a state, actions, transition and reward. Our discretized visual observation is an approximate state, since it omits some dynamics and lost-target history.
- The improved state uses reachable predicted error and camera-compensated target motion. Camera pose is known software information.
- Reward encourages low visible error, adds a bonus inside 40 pixels, penalizes lost detections and moving commands. Training uses 360 steps, while the latest test uses 480. Loss does not end an episode.

Sources:
- improved_agent.py: correction and encode
- environment.py: observe and step
- improvement_protocol.json
- submission_protocol.json

## Slide 9: Q-learning algorithm

Duration: 40 seconds

- Q stores the expected future return for each state and action. Alpha controls how much a new observation changes a value, and gamma discounts future reward.
- Epsilon chooses a random action during exploration. Otherwise we select the largest Q value. Evaluation uses epsilon zero.
- The improved table has 1,226 rows and five columns. Reflection and axis sharing map physical actions into a common representation. Explain the terminal branch in the actual code, then move to model improvements.

Sources:
- improved_agent.py: STATE_COUNT and update
- agent.py: original table
- improve.py: epsilon_at

## Slide 10: Baseline vs. improved RL

Duration: 40 seconds

- The baseline uses gain 0.4 and deadband eight, then quantizes to the same five actions. It never learns.
- The original table uses coarse signed error and motion bins. Improved RL uses finer bins near the centre, one-step motion prediction and reachable-error clipping.
- Symmetry sharing reduces duplicate learning. Potential shaping helps training, but final comparisons always use the unchanged environment reward. Next, show how the models were trained.

Sources:
- baseline.py
- agent.py: encode_state
- improved_agent.py: encode and learning_reward
- results/improved/frozen_selection.json

## Slide 11: Training and experiments

Duration: 45 seconds

- All three training seeds are retained: 42, 123 and 456. Improved training runs 1,200 episodes of 360 steps with alpha 0.1 and gamma 0.9.
- Epsilon decays exponentially from 0.35 toward a 0.01 floor and stays at 0.01 for the last fifth. The chart shows a 20-episode moving mean of original rewards and errors.
- The earlier alpha experiment tested 0.01, 0.1 and 0.5 for 300 episodes per seed. Its results belong to the historical experiment. Improved configuration and checkpoint selection used validation only, then froze all three tables.
- The latest movement study uses validation seeds 3000000–3000003 and held-out seeds 4000000–4000011 across four patterns, each 480 steps. Transition to its paired comparison.

Sources:
- improvement_protocol.json
- results/improved/frozen_selection.json
- results/improved/train_seed{42,123,456}.csv
- results/experiment_config.json
- submission_protocol.json

## Slide 12: Performance evaluation

Duration: 45 seconds

- All four controllers replay the same 48 saved trajectories: 12 path seeds across four motion patterns. Baseline has 48 episodes, and each RL version has 144 because all three trained agents run each path.
- Read the retained Improved RL column against the baseline. Error and loss decrease and original reward rises, but success falls and actual movements increase.
- The optional movement trial reuses the same tables and applies a margin of 0.3 to moving action values. It is a separate policy and was not promoted. All values are means, not confidence intervals. Next, interpret the trade-offs.

Sources:
- results/final_optimization/comparison_summary.csv: pattern=all
- results/final_optimization/RESULTS.md
- results/final_optimization/deployment.json

## Slide 13: Results and analysis

Duration: 35 seconds

- Relative to baseline, Improved RL reduces mean error by 8.38 percent and loss by 80.29 percent. Original cumulative reward increases by 12.69 percent.
- The main error reduction occurs on fast motion. Success at 40 pixels falls by 4.58 percentage points and actual movements rise by 104.05 percent. Average error and threshold success measure different things.
- The movement trial reduces Improved RL moves by only 1.74 percent on the fresh test. It was ineligible on validation and did not meet the required ten percent movement reduction. The predeclared gate therefore retains Improved RL. Transition to the live system.

Sources:
- results/final_optimization/comparison_summary.csv
- submission_protocol.json: promotion_gate
- results/final_optimization/frozen_selection.json
- Calculations use unrounded all-pattern means

## Slide 14: Final application and live demonstration

Duration: 25 seconds

- Show the current Stitch-inspired application. Identify the simulator overview, the only camera feed, the tight detector box and the centre crosshair.
- Choose the controller and motion pattern, then demonstrate Start, Pause and Reset. Select 15, 20, 30 or 40 pixel precision tolerance. This changes the display metric only.
- Playback speed from 0.5x to 4x changes timing, not simulation physics or saved scores. Use F11 or the fullscreen button. The live demonstration itself is outside the presentation timing.

Sources:
- dashboard_app.py
- dashboard_session.py
- precision.py
- results/stitch_redesign/render_1920x1080_live.png

## Slide 15: Analytics, comparison and project information

Duration: 20 seconds

- Performance Analytics reads real saved logs. Model Comparison displays saved evaluation results, separate from the current episode.
- The Project Information page explains the algorithm, system scope and assistance declaration. Use these views during the demonstration if the examiner asks about evidence.
- Transition: the project works, but the evaluation also identifies clear limitations.

Sources:
- dashboard_data.py
- dashboard_renderer.py
- results/stitch_redesign/render_1920x1080_{analytics,comparison,information}.png

## Slide 16: Conclusion and limitations

Duration: 30 seconds

- We completed a software-only tracking system, trained manual Q-tables and evaluated every controller on paired paths.
- Improved RL reduces error and target loss on the latest test, while excessive movement and reduced threshold success remain limitations.
- The model handles a simple synthetic red target. Future work should test richer motion history, smoother actions, improved vision under distractors, and new untouched test data.
- Disclose substantial ChatGPT and Codex assistance in implementation, experiments, testing, design and documentation. The group remains responsible for understanding and defending the work. Close and invite questions.

Sources:
- README.md: limitations and viva preparation
- AI_ASSISTANCE.md
- results/final_optimization/comparison_summary.csv

## Slide 17: Thank You

Duration: 5 seconds

- Thank the instructor and audience. Invite questions about the state design, reward, paired evaluation or live application.

Sources:

