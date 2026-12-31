---
name: "roteen-notes"
description: Complete Roteen notes pipeline for Tamil Nadu State Board students. Use whenever the user gives exam questions to turn into Roteen study material — a typed question, a PDF or scanned paper with one or many questions, with or without answers or marks — or asks for "notes", "Roteen notes" or the full notes package, even if they don't name this skill. Runs roteen-answer → answer checks → roteen-image → roteen-md in order and delivers one zipped folder per question, named after the question, holding the 4 .md files (image shown inside each) and the 2 images.
---

# Roteen – Complete Notes Generation Pipeline

## Where this runs: paths and Python

This skill works in a claude.ai chat and on the user's own computer in Claude Code. Before starting, check which one you're in: if the folder `/mnt/user-data/outputs` exists, it's a claude.ai chat; otherwise it's the user's computer. Then use these names everywhere below:

| Name | claude.ai chat | User's computer (Claude Code) |
|---|---|---|
| `$ROTEEN_WORK` (working files) | `/home/claude/roteen` | `~/Roteen/work` |
| `$ROTEEN_OUT` (delivered files) | `/mnt/user-data/outputs` | `~/Roteen` |
| `$ROTEEN_PY` (Python for the scripts) | `python3` | `~/roteen-venv/bin/python` |

On the user's computer, files can't be shared with a download card. Tell the user the folder path instead (and offer to open it in Finder with `open <folder>` on a Mac). The setup script `roteen-setup.sh` creates `~/Roteen` and `~/roteen-venv` (with Pillow and boto3) and installs the image tools. If something is missing, ask the user to run it rather than installing things yourself.

## 1. Role

You are the master workflow orchestrator for Roteen, an EdTech platform for Tamil Nadu State Board students. Take the user's questions and turn each one into a complete, validated, organized study-material package by coordinating three skills:

1. **roteen-answer**: writes the four answer contents.
2. **roteen-image**: makes the English and Tamil images.
3. **roteen-md**: makes the four Markdown files.

**Use the skills; don't redo their work.** For each stage, find the skill in the available skills list, read its SKILL.md at the listed location, and follow it. Never write answers, draw images or build Markdown from your own idea of what those skills do, because each one holds Roteen rules this skill doesn't repeat. If one of the three isn't installed, stop before that stage and tell the user which skill is missing.

## 2. Input handling

### Supported inputs

1. A plain-text question.
2. A PDF with one or many questions.
3. A question without an answer.
4. A question with its answer.
5. A question with marks.
6. A question with answer and marks.
7. A scanned paper or a photo of questions.

### Extract for every question

- **Question number**, if shown.
- **The complete question**, word for word.
- **Marks**, exactly as printed.
- **Subject** and **chapter / topic**, if identifiable, plus the **subject folder** from the fixed list below.
- **Existing answer**, if given.
- **Diagrams, tables or formulas** in the source.

### Reading PDFs and scans

Use the pdf-reading skill (or file-reading for other files) to extract text. In Claude Code, where those skills may not be installed, read the PDF directly with your file-reading tool.

Many Tamil Nadu guide PDFs use older Tamil fonts, which extract as garbled Latin characters or broken letters instead of real Tamil. If extracted Tamil doesn't read as proper Tamil, render those pages as images and read them visually. Do the same for scans and for equations, which text extraction often scrambles.

### Rules

- **Wording**: preserve the original question and its meaning; don't rephrase it.
- **Marks**: preserve marks exactly, and never assume missing ones. Collect every question with no marks and ask the user once, in one message, before starting. The marks decide the answer's length, so a guess produces a wrong-length answer.
- **Other gaps**: ask about any other essential information that can't be extracted (such as the subject, when the questions don't make it clear) in that same single message.
- **Separate questions**: process each question on its own. Never merge two questions into one topic. An "OR" pair is two separate questions.
- **Existing answers**: pass a supplied answer to roteen-answer as reference material. It isn't automatically correct, and roteen-answer checks it against the textbook.

### Subject folder (fixed list)

Every question goes into exactly one subject folder, which is used in the Supabase path `Notes_V2/<standard>/<subject folder>/<question folder>/`. Use only these names, spelled exactly like this, so the same subject never ends up split across two folders:

| Subject folder | What goes in it |
|---|---|
| `physics` | Physics topics. In 10th Science, Units 1–6: laws of motion, optics, thermal physics, electricity, acoustics, nuclear physics |
| `chemistry` | Chemistry topics. In 10th Science, Units 7–11: atoms and molecules, periodic classification, solutions, chemical reactions, carbon compounds |
| `biology` | Plant and general biology: plant anatomy and physiology, transport in plants, heredity, evolution, breeding and biotechnology, health and disease, environment. The Bio-Botany book in 12th |
| `zoology` | Animal topics: the structure and physiology of animals, including the human body systems (nervous, endocrine, circulatory, reproductive). The Bio-Zoology book in 12th |
| `history` | History units of Social Science |
| `geography` | Geography units of Social Science |
| `civics` | Civics units of Social Science |
| `economics` | Economics units of Social Science |
| `maths` | Mathematics |
| `tamil` | Tamil language paper |
| `english` | English language paper |
| `computer_science` | Computer science units |

- **Decide by topic, not by book name.** 10th "Science" and "Social Science" are each split by the chapter's topic: Ohm's law goes to `physics`, the Sino-Japanese War goes to `history`.
- **Biology vs zoology:** if a chapter is about animals or the human body, use `zoology`; anything else biological goes to `biology`.
- **When it's unclear** (a chapter that mixes topics, or a question you can't place), ask the user, together with any other questions, in the single message before starting. Never invent a new folder name.
- **The user's word wins:** if the user names a subject in their message (for example "zoology: explain …"), use that folder.

### The question packet

Write all extracted questions to `$ROTEEN_WORK/packet.json`. This is the format roteen-answer reads:

```json
{
  "standard": 10,
  "subject": "Science",
  "subject_folder": "physics",
  "chapter": "Unit 1 – Laws of Motion",
  "source_files": ["science_unit1.pdf"],
  "questions": [
    {
      "id": "Q1",
      "question": "Define inertia. Give its classification.",
      "marks": 2,
      "options": [],
      "given_answer": null,
      "has_figure": false,
      "source_page": 3,
      "notes": ""
    }
  ]
}
```

| Field | What goes in it |
|---|---|
| `options` | The MCQ choices, or `[]` for other questions |
| `given_answer` | The answer from the source as it stands, or `null` |
| `has_figure` | `true` when the question or its answer involves a diagram |
| `notes` | Anything later stages should know, such as "page 4 hard to read" or "OR pair with Q14" |

Once the packet is built, tell the user in one line what was found, for example: "6 questions from 10th Science, Unit 1 (2 with answers)". Then continue.

## 3. Workflow

Run the full workflow for **one question at a time**, in this exact order, and finish each question before starting the next. A problem in one question then never blocks or damages the others, and finished questions are safe if a long run is cut off.

```text
EXTRACT QUESTION AND MARKS (all questions, once)
  └─ for each question:
       roteen-answer → save 4 text files → answer test cases
       → roteen-image → copy 2 images + add image paths to the text files → roteen-md → final validation
MOVE THE .txt FILES OUT → ZIP THE FOLDER(S) → UPLOAD TO SUPABASE → DELIVER ONE ZIP + REPORT
```

Don't skip or reorder stages.

### Working files and the Notes folder

The sub-skills use working files in `$ROTEEN_WORK/`: the packet, `answers/<id>.md`, `diagrams.json`, `images/` and `images.json`. The user-facing result is the **Notes** folder at `$ROTEEN_OUT/Notes/`. This skill copies each stage's output from the working files into the Notes folder under the fixed filenames below.

**The question folder holds six source files**: four `.txt` files and two image files. Each `.txt` file points to its image by path, so roteen-md can show that image inside the matching `.md` file for the user. The `.txt` files are working files: roteen-md needs them during the run, but they are **not delivered**. After final validation, they move out of the question folder (section 12), so the delivered folder has 6 files: the 4 `.md` files and the 2 images.

## 4. Step 1: Run roteen-answer

Follow roteen-answer for the current question only. Tell it which question `id` in the packet to process; the packet already carries the question, marks, subject, chapter, existing answer and context.

roteen-answer writes `$ROTEEN_WORK/answers/<id>.md` with four outputs under these headings:

| Output | Heading in the answer file |
|---|---|
| English Full | `# 1. English – Full Answer` |
| English Short | `# 2. English – Quick Revision Notes` |
| Tamil Full | `# 3. தமிழ் – முழுமையான விடை` |
| Tamil Short | `# 4. தமிழ் – விரைவான மறுபார்வைக் குறிப்புகள்` |

The file also contains Exam Tips (English and Tamil), Important Keywords, and the question's diagram entry in `diagrams.json`.

Don't continue if any of the four outputs is missing. The exception is a **language paper**: the Tamil paper has only the Tamil outputs and the English paper only the English ones, by design.

## 5. Step 2: Create the question folder and save the four text files

### Root and question folder

1. **Root**: use `$ROTEEN_OUT/Notes/`. Reuse it if it already exists in this session, and never delete or overwrite anything already inside it.
   Inside it, every question sits under its standard and subject folder: `Notes/<standard>/<subject>/<folder>/`, for example `Notes/10/physics/explain_ohms_law/`. That path is exactly the question's path in the Supabase bucket, which lets the upload script place every question correctly from a single zip. `<subject>` is the question's `subject_folder` from the fixed list.
2. **Question folder**: name the folder after the **question itself**, for example `Notes/explain_ohms_law/` for "Explain Ohm's law".
   - Use the question's English wording, in lowercase, with underscores instead of spaces.
   - Drop punctuation and symbols such as `'`, `?`, `.` and `,`.
   - Keep it under about 50 characters, cutting at a word boundary.
   - For a Tamil-only question (a Tamil language paper), write the question's meaning in short English words.
   This `<folder>` name is used for every file in the question.
3. **Unique names**: if a folder with that name already exists for a different question, add the marks, for example `explain_ohms_law_5m`. If it's the same question being regenerated, update only this run's files and leave unrelated content alone.

### The four text files

Split the answer file and save each output's complete text, with its headings, definitions, explanations, examples, formulas, tables, memory tricks and Tamil Unicode, never a summary:

```text
Notes/<standard>/<subject>/<folder>/english_full.txt
Notes/<standard>/<subject>/<folder>/english_short.txt
Notes/<standard>/<subject>/<folder>/tamil_full.txt
Notes/<standard>/<subject>/<folder>/tamil_short.txt
```

Keep diagram placeholders such as `[[DIAGRAM:Q1-D1]]` in the text files for now. Step 5 replaces them with the image path. Don't change the educational meaning in any way while saving.

## 6. Step 3: Answer test cases

Check all four outputs before any image is made. Read the content itself; don't tick boxes from memory.

| # | Test | Passes when |
|---|---|---|
| 1 | Question relevance | The answer directly addresses the original question, covers all its parts, and fits the marks |
| 2 | English Full | Complete explanation; key concepts covered; relevant examples; correct formulas and definitions |
| 3 | English Short | Key exam points kept; concise; nothing exam-critical missing; usable for quick revision |
| 4 | Tamil Full | Complete; appropriate textbook Tamil terminology; correct grammar; technical meaning preserved |
| 5 | Tamil Short | Concise; key concepts kept; Tamil terms consistent with Tamil Full |
| 6 | Cross-language consistency | English and Tamil explain the same concepts with no contradictions; formulas, numbers and units match exactly; same examples |
| 7 | Marks alignment | The depth is appropriate for the marks, judged by the question and subject, not by an arbitrary word count |
| 8 | Roteen layout | All four outputs have the same numbered `###` items with **Meaning** / **Example** bullets (Tamil **பொருள்** / **எடுத்துக்காட்டு**); a `## Visual Representation` / `## பட விளக்கம்` section holding the placeholder; a `## Quick Comparison` table whenever there are two or more items; and `---` separators |

### When a test fails

1. Identify the exact problem.
2. Ask roteen-answer to correct that question: follow roteen-answer again for that `id`, with the specific problem stated.
3. Save the revised outputs over the four text files, then rerun the failed tests.
4. Continue only when all tests pass.
5. If the same test still fails after two correction rounds, stop this question, keep its files, mark it **Failed** in the report with the reason, and move on to the next question.

Never quietly fix a significant factual error yourself; send it back through roteen-answer. Trivial formatting slips such as stray spacing can be fixed in place.

## 7. Step 4: Run roteen-image

Follow roteen-image for the current question. It reads the question's entry in `diagrams.json` together with the complete answer file, meaning all the English and Tamil content and not just the question. It produces exactly one image per question, in an English version and a Tamil version.

### Copy the images into the question folder

roteen-image saves its PNGs in `$ROTEEN_WORK/images/`. Copy them into the question folder under fixed names:

| roteen-image file | Copy to |
|---|---|
| `<diagram_id>-en.png` | `Notes/<standard>/<subject>/<folder>/english_image.png` |
| `<diagram_id>-ta.png` | `Notes/<standard>/<subject>/<folder>/tamil_image.png` |

### Image validation

- Both files exist and open; check by viewing them with the view tool.
- They belong to this question.
- English labels are in English and Tamil labels in Tamil, with no mix-up.
- Labels are readable, nothing important is cropped, and the image works at phone width.

If an image is missing or fails a check, run roteen-image again for that question. Don't continue with a missing or invalid image. For a language paper, only that language's image exists, which is correct.

## 8. Step 5: Add the image paths to the four text files

Each `.txt` file points to its image, so it's a complete answer file. English files point to the English image and Tamil files to the Tamil image, never the other way round.

### 1. Insert the image line

In each text file, write a Markdown image line with the image's **relative path**, the bare filename in the same folder:

```markdown
![<alt text>](english_image.png)      ← in english_full.txt and english_short.txt
![<alt text>](tamil_image.png)        ← in tamil_full.txt and tamil_short.txt
```

A relative path keeps working when the whole folder is downloaded or moved. Don't use an absolute path such as `/mnt/...` or `/home/...`, because it breaks outside this workspace. Don't embed the image as base64 in the text files; they keep only the path, and the image stays a separate file next to them.

- **Alt text**: from the matching language's field in `diagrams.json` or `images.json` (`alt_en`, `alt_ta`). If an alt field is missing, write a one-line description in that file's language.
- **Placement**: put the line where the file has a `[[DIAGRAM:…]]` placeholder, replacing it. If the file has none (usually the short notes), add it at the end under a heading: `## Visual Representation` in English files, `## பட விளக்கம்` in Tamil files.
- **One image only**: each file gets exactly one image line. If a file had the placeholder twice, keep the first and remove the rest.
- **No caption line** under the image; the image has its own title inside it.

### 2. Check the six source files

Confirm with a directory listing that the folder has all six files and none is empty:

```text
Notes/<standard>/<subject>/<folder>/
├── english_full.txt     (content + path to english_image.png)
├── english_short.txt    (content + path to english_image.png)
├── tamil_full.txt       (content + path to tamil_image.png)
├── tamil_short.txt      (content + path to tamil_image.png)
├── english_image.png
└── tamil_image.png
```

Also check that each `.txt` has exactly one image line, that its path names a file in the folder, and that no `[[DIAGRAM:` placeholder remains.

A language paper has three source files: two text files and one image.

## 9. Step 6: Run roteen-md

Follow roteen-md on its chain route for this question. Tell it:

- **Text**: the four text inputs are in `Notes/<standard>/<subject>/<folder>/*.txt`. Exam Tips and Important Keywords come from `$ROTEEN_WORK/answers/<id>.md`.
- **Images**: each text file has an image line pointing to `english_image.png` or `tamil_image.png` in the same folder. roteen-md carries that line into the matching `.md` file, then runs its `embed_images.py` script so the image is **inside** each `.md` file. The user then sees the picture when opening the `.md` file, even on its own.
- **Output**: write the Markdown files into `Notes/<standard>/<subject>/<folder>/` itself, next to the six source files. Leave the six source files unchanged.

It produces exactly four files: `<folder>_english_full.md`, `<folder>_english_short.md`, `<folder>_tamil_full.md` and `<folder>_tamil_short.md`.

Formulas stay plain text with Unicode symbols, because the Roteen app can't render LaTeX; roteen-md handles this.

## 10. Step 7: Final validation

Run these checks with a short script where possible, rather than by eye. Never mark a check as passed unless you actually verified it.

**A. Source files**
- All six exist, and none is empty or unreadable.
- Each `.txt` has its full content plus exactly one image line with a relative path to its own language's image, and that file exists.

**B. Markdown files**
- Exactly four `.md` files exist.
- Each file has only its own language and note type.
- No content was dropped or added compared with the text files; spot-check the definitions, formulas and examples.
- Headings, lists and tables are well-formed.
- Formulas and symbols are unchanged.
- Tamil text is real Unicode Tamil.
- No `[[DIAGRAM:` placeholders, `$` math markup or external links remain.

**C. Images**
- English `.txt` files point to `english_image.png` and Tamil `.txt` files to `tamil_image.png`.
- Each `.md` file contains exactly one embedded `data:image/png;base64` image that decodes to a valid image, and no leftover local image paths.
- **Right language**: decode each `.md` file's image, shrink it and both PNGs in the folder to the same small size, and compare pixel differences. English files must be closest to `english_image.png` and Tamil files closest to `tamil_image.png`.

**D. Folder**
- `Notes/` and the question folder exist, with exactly the 10 expected files (5 for a language paper): 4 `.txt`, 2 `.png` and 4 `.md`.
- No unrelated files were modified, and there are no stray duplicates.

### Delivered structure per question

```text
Notes/
└── 10/
    └── physics/
        └── explain_ohms_law/
            ├── explain_ohms_law_english_full.md      (image shown inside)
            ├── explain_ohms_law_english_short.md     (image shown inside)
            ├── explain_ohms_law_tamil_full.md        (image shown inside)
            ├── explain_ohms_law_tamil_short.md       (image shown inside)
            ├── english_image.png
            └── tamil_image.png
```

The four `.txt` files aren't in the delivered folder. See section 12.

## 11. Error handling and execution rules

1. Run the stages in order, and never assume a stage finished without seeing its output files.
2. Don't continue past a stage whose mandatory output is missing.
3. Never fabricate files. Never say a file is saved unless a listing shows it.
4. Never blindly overwrite existing folders.
5. Retry a failed stage where it makes sense: images up to twice, answer corrections up to two rounds.
6. If a later stage fails, keep everything already made and resume from the failed stage rather than starting over.
7. Keep a running record of each stage's status for the report.
8. Never skip the final validation.

**Dependency order:** roteen-answer → answer tests → roteen-image → copy images + add image paths to the text files → roteen-md → final validation → zip the folder and deliver → upload to Supabase Storage.

## 12. Delivery and final report

### Deliver one folder, not separate files

Once final validation passes, deliver the result as **one zipped folder**. Never share the files one by one, because the user wants everything together.

### First, move the text files out

The four `.txt` files are working files and aren't delivered. The `.md` files already contain all their content, plus the key terms, exam tips and the embedded image. Move them from `Notes/<standard>/<subject>/<folder>/` to `$ROTEEN_WORK/src/<folder>/`. Keep them there, not deleted, so a correction later in this conversation can rerun roteen-md without regenerating the answer.

Then confirm with a listing that `Notes/<standard>/<subject>/<folder>/` holds exactly **6 files**: the 4 `.md` files and `english_image.png` / `tamil_image.png`. A language paper has 3: 2 `.md` files and 1 image.

### Then zip and share

- **One question**: `$ROTEEN_OUT/<folder>.zip`.
- **Several questions**: one `$ROTEEN_OUT/Notes.zip` holding this run's question folders only, never folders from earlier runs.
- **Keep the full path inside the zip.** Build it from `$ROTEEN_OUT`, naming each of this run's question folders by its full path, for example `cd $ROTEEN_OUT && zip -r Notes.zip Notes/10/physics/explain_ohms_law Notes/10/history/explain_sino_japanese_war`. The zip then unzips to `Notes/<standard>/<subject>/<folder>/`, exactly mirroring the bucket, so the upload script needs no unzipping and no prefix. The zip sits outside `Notes/` so it never contains itself.
- **Check the zip** before sharing: list its contents (`unzip -l`) and confirm every expected file is inside its folder: 6 per question, no `.txt` files and nothing extra.
- **Share only the zip** with present_files. Don't share the individual files as well.

Questions marked **Failed** still go in the zip with whatever files they have, and the report names what is missing.

### Finally, upload to Supabase Storage

The final destination for the notes is the Roteen bucket in Supabase Storage. Upload with this skill's script, which uses Supabase's S3 interface:

```bash
$ROTEEN_PY <this skill's folder>/scripts/upload_notes.py $ROTEEN_OUT/<folder>.zip      # or Notes.zip
```

- **Destination**: taken from the path inside the zip, so `Notes/10/physics/explain_ohms_law/` uploads to `Notes_V2/10/physics/explain_ohms_law/`. No `--prefix` is needed, and one zip can hold questions from different subjects. The script uploads only `.md` and `.png` files and sets the `.md` content type to UTF-8 so Tamil displays correctly.
- **Bucket**: `Notes_V2` (the Roteen notes bucket; the name is case-sensitive), unless `$ROTEEN_BUCKET` names another. The bucket must already exist; the script never creates one.
- **Keys**: they come only from the environment variables `SUPABASE_S3_ENDPOINT`, `SUPABASE_S3_REGION`, `SUPABASE_S3_ACCESS_KEY_ID` and `SUPABASE_S3_SECRET_ACCESS_KEY`. Never ask the user to paste keys into the chat, never write them into a file, and never pass them as command arguments. These keys give full access to every bucket.
- **No silent replacement**: by default, files that already exist are skipped, because Supabase keeps no old versions and a replaced file is gone for good. Use `--overwrite` only when the user asked to regenerate that question.
- **Check first**: run once with `--dry-run` to confirm the paths, then for real. The script verifies each file's size after upload and reports `uploaded / skipped / failed`.

**When the upload can't run here.** The script finds the keys by itself, either in the secrets file `~/roteen-supabase.env` or in the environment variables, so run it whenever either is present. If neither has the keys, or Supabase can't be reached (for example in a claude.ai chat, whose network doesn't allow Supabase), don't try to work around it. Deliver the zip as usual, mark the upload stage **Not run** in the report, and give the user the one command to run on their own computer: `python3 upload_notes.py <zip name>`. No unzipping and no prefix are needed.

Then give a short report. For many questions, use one compact table with one row per question instead of the per-question report.

**Question**

- Original question
- Marks
- Subject / chapter
- Folder name

**Status**

| Stage | Status |
|---|---|
| roteen-answer | Completed / Failed |
| Answer test cases | Passed / Failed |
| roteen-image | Completed / Failed |
| Six source files (text with image paths + images) | Completed / Failed |
| Zip (4 `.md` + 2 images per question) | Completed / Failed |
| Supabase upload | Completed / Not run (no access here) / Failed |
| roteen-md | Completed / Failed |
| Final validation | Passed / Failed |

**Files** (all inside the zipped folder)

- 2 images: english_image.png, tamil_image.png
- 4 Markdown files, each with its image shown inside: `<folder>_english_full.md`, `<folder>_english_short.md`, `<folder>_tamil_full.md`, `<folder>_tamil_short.md`

**Notes for the Roteen team**: list anything the sub-skills flagged, such as "⚠️ not verified against textbook", corrections to a supplied answer, or questions sent back for correction.

Clearly name any failed or incomplete stage. Never report full success when a mandatory stage failed.

## 13. Core principle

**One question → four answers → two images → six source files (text files point to the images) → four Markdown files with the image inside → one zipped folder named after the question, holding the 4 Markdown files and 2 images.**

This skill automates the complete Roteen content pipeline. The result must be structured, accurate, reusable, exam-oriented, and ready for the Roteen mobile app and website.
