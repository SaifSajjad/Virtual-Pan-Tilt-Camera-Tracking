# Presentation generation source

The deck uses JavaScript and @oai/artifact-tool. Diagrams, tables, text and the motion comparison chart are editable. The PDF is a high-resolution, static version made from final slide renders (2560 x 1440).

Build workspace: C:/Users/jamsh/Documents/7th semester/RL Project
Maintained project evidence: C:/Users/jamsh/Documents/ChatGPT/RL project

Scripts expect the installed Codex runtime under the user profile, the existing logo asset named in build.mjs, and the official Microsoft Aptos fonts in .presentation-build/fonts. Fonts were downloaded from https://www.microsoft.com/en-us/download/details.aspx?id=106087. Georgia uses the Windows system font.

Run assets.py with the project's Python 3.11 environment, then `node .presentation-build/build.mjs`. The PPTX finalizer writes a new output and refuses to overwrite an existing final file. Its direct PDF export is unavailable in this installed runtime, so run `node .presentation-build/verify.mjs` and then pdf_and_package.py with the Codex Python runtime. Preview generation and PDF packaging are separate from all training/evaluation code.

Speaker notes target 8 minutes 40 seconds excluding the live demonstration and questions. Slide 15 provides supplementary interface views. The results on slides 12 and 13 come exclusively from the final paired evaluation, not earlier test sets.

Design reference: C:/Users/jamsh/Downloads/Meerab Shahid Presentation.pptx. The adapted elements are its palette, Georgia cover/closing, burgundy presenter panel, Aptos body hierarchy, thin footer rule and restrained page numbers.

Screenshots: maintained results/stitch_redesign, render_1920x1080 views. These are actual Pygame renderer snapshots. The supplied native fullscreen screenshots were also inspected for consistency. Environment frames and colour mask were generated from the maintained environment, detector and frozen model without retraining.
