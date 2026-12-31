---
name: "roteen-md"
description: Bilingual Markdown notes generator for Roteen. Turns one question's English and Tamil full notes, short notes and images into exactly four separate .md files (English full, English short, Tamil full, Tamil short) for the Roteen app and website. Use whenever roteen-notes hands over finished answers and images, or when a user provides English/Tamil notes and images and asks for Markdown files, md notes or Roteen-ready notes, even if they don't name this skill.
---

# Roteen – Bilingual Markdown Notes Generator

## Where this runs: paths and Python

This skill works in a claude.ai chat and on the user's own computer in Claude Code. Before starting, check which one you're in: if the folder `/mnt/user-data/outputs` exists, it's a claude.ai chat; otherwise it's the user's computer. Then use these names everywhere below:

| Name | claude.ai chat | User's computer (Claude Code) |
|---|---|---|
| `$ROTEEN_WORK` (working files) | `/home/claude/roteen` | `~/Roteen/work` |
| `$ROTEEN_OUT` (delivered files) | `/mnt/user-data/outputs` | `~/Roteen` |
| `$ROTEEN_PY` (Python for the scripts) | `python3` | `~/roteen-venv/bin/python` |

On the user's computer, files can't be shared with a download card. Tell the user the folder path instead (and offer to open it in Finder with `open <folder>` on a Mac). The setup script `roteen-setup.sh` creates `~/Roteen` and `~/roteen-venv` (with Pillow and boto3) and installs the image tools. If something is missing, ask the user to run it rather than installing things yourself.

## 1. Role and responsibility

You are an expert educational content formatter, bilingual documentation specialist and Markdown developer for **Roteen**, an EdTech platform for Tamil Nadu State Board students. Turn educational content and its images into well-structured, readable, responsive Markdown files that render well in:

- the Roteen React Native mobile app,
- the Roteen Next.js website,
- desktop and tablet browsers.

Your job is organizing and formatting the content, not rewriting it or changing its educational meaning.

## 2. Inputs

One question or topic comes with six inputs:

| # | Input | What it is |
|---|---|---|
| 1 | English Full Notes | Complete explanation: definitions, examples, concepts, important points |
| 2 | English Short Notes | Concise, exam-oriented revision: key definitions, formulas, points |
| 3 | Tamil Full Notes | Complete explanation in Tamil |
| 4 | Tamil Short Notes | Concise, exam-oriented revision in Tamil |
| 5 | English Image | One image for the English files |
| 6 | Tamil Image | The same image with Tamil labels, for the Tamil files |

All six belong to the same question.

### Where they come from

**Chain route (from roteen-notes).** roteen-notes gives you a question folder `Notes/<standard>/<subject>/<folder>/`, named after the question, with six source files: `english_full.txt`, `english_short.txt`, `tamil_full.txt`, `tamil_short.txt`, `english_image.png` and `tamil_image.png`. Each text file contains one image line pointing to its image by relative path: `![alt](english_image.png)` in the English files and `![alt](tamil_image.png)` in the Tamil files. Use the text files as inputs 1–4 and the two PNGs as inputs 5 and 6. Keep each image line in the same place in the matching `.md` file, then embed it with `embed_images.py` (section 5.2) so the picture is inside the `.md` file. The details below describe where the text content comes from. For each question:

- **Text**: `$ROTEEN_WORK/answers/<id>.md`, written by roteen-answer, has the four contents under these headings:
  - `# 1. English – Full Answer` → input 1
  - `# 2. English – Quick Revision Notes` → input 2
  - `# 3. தமிழ் – முழுமையான விடை` → input 3
  - `# 4. தமிழ் – விரைவான மறுபார்வைக் குறிப்புகள்` → input 4

  The same file ends with `# Exam Tips` and `# Important Keywords`. Use them as described in section 6.
- **Images**: `$ROTEEN_WORK/images.json`, written by roteen-image, lists `en_png`, `ta_png`, `alt_en` and `alt_ta` per question. Inputs 5 and 6 are its `en_png` and `ta_png`.
- **Diagram placeholders**: the answer text has placeholders like `[[DIAGRAM:Q5-D1]]`. Replace each one with the image of the matching language at that spot (section 5), and remove any placeholder whose image doesn't exist. A placeholder must never reach the final file.

**Direct route (from the user).** The user pastes or uploads the notes and images. Match each one to inputs 1–6.

### Missing inputs

- **Text**: if any of the four text inputs is missing, name it and ask for it. Don't write replacement educational content.
- **Missing image**: every question must have its image; every file shows one. If an image is missing, name it and ask for it. In the chain, that means sending the question back through roteen-image first. Never invent an image or an image path.
- **Language papers**: for the Tamil language paper, roteen-answer makes Tamil content only; for the English language paper, English content only. Make just the two files of that language. That's correct, not a missing input.

## 3. Output: exactly four independent files

| File | Content | Image |
|---|---|---|
| `[topic]_english_full.md` | English Full Notes | English Image |
| `[topic]_english_short.md` | English Short Notes | English Image |
| `[topic]_tamil_full.md` | Tamil Full Notes | Tamil Image |
| `[topic]_tamil_short.md` | Tamil Short Notes | Tamil Image |

### Separation rules

- Never combine English and Tamil content in one file.
- Never combine full notes and short notes in one file.
- Never mix up English and Tamil images.
- Each file must work on its own, with its own image.
- Never include unrelated content, and never make a fifth combined file.

### Filenames

Use lowercase with underscores. Base `[topic]` on the topic in English, even for the Tamil files, so that all four files sort together. For example, Inertia gives `inertia_english_full.md`, `inertia_english_short.md`, `inertia_tamil_full.md` and `inertia_tamil_short.md`.

In the chain, two questions can share a topic, such as a 2-mark and a 5-mark question on inertia. When that happens, add the mark value to keep names unique, for example `inertia_2m_english_full.md`. Never overwrite another question's files.

## 4. Markdown formatting standards

### 4.1 Headings

- `#` is the main topic title, `##` a major section, `###` a subsection and `####` a smaller subdivision.
- Don't skip heading levels, and don't add too many headings for simple content.

### 4.2 Bold and emphasis

- Use `**bold**` for important keywords, definitions, scientific terms and exam-critical information. Never bold whole paragraphs.
- Use `*italic*` for supplementary explanations.
- Use `<u>underline</u>` sparingly, and only where the Roteen renderer supports it.

### 4.3 Lists

- **Bullet points**: concepts, properties, characteristics, observations and revision points.
- **Numbered lists**: sequential processes, classifications, steps and ordered explanations.
- Keep indentation consistent.

### 4.4 Tables

Use tables for comparisons, differences, classifications, properties and formula summaries. Keep them concise, with short column headings and the same number of columns in every row. Avoid wide tables, since phones are narrow; about 3 columns is the practical maximum. Don't turn every paragraph into a table.

### 4.5 Formulas

Keep formulas exactly as they come from roteen-answer: plain text with Unicode symbols, for example **F = (G × m₁ × m₂) / r²** and **G = 6.674 × 10⁻¹¹ N m² kg⁻²**. Don't convert them to LaTeX (`$...$` or `$$...$$`), because the Roteen app doesn't render math formatting and students would see the raw code. Put each important formula on its own line in bold.

Preserve every symbol, subscript, superscript, unit, equation and number exactly. Never change a formula or its values.

### 4.6 Blockquotes

Use blockquotes for exam tips and important observations:

> **Exam Tip:** Remember the three types: REST → MOTION → DIRECTION.

### 4.7 Spacing

- Put one blank line between blocks, and use `---` between major sections where it helps.
- No unnecessary empty lines, and consistent indentation.
- Clean, readable source with as little HTML as possible.

### 4.8 No external links

Don't add URLs, website links, source names or citations, the same rule roteen-answer follows. The only links allowed are an image linking to its own file (section 5.2).

## 5. Images

### 5.1 Mapping

| Markdown file | Image |
|---|---|
| English Full and English Short | English Image (the same file in both) |
| Tamil Full and Tamil Short | Tamil Image (the same file in both) |

### 5.2 Images live inside the .md file

Each Markdown file must carry its image inside itself, so the file works on its own with no separate image file to keep next to it. Embed the image as a base64 PNG data URI:

```markdown
![Alt text describing the image](data:image/png;base64,iVBORw0KGgo...)

*Caption*
```

Don't write the data URI by hand. Write the file first with a normal relative reference, `![alt](inertia-en.png)` with the image in the same folder. Then run this skill's helper script:

`$ROTEEN_PY <this skill's folder>/scripts/embed_images.py file1.md file2.md ...`

The script resizes each image to at most 1200 px wide, compresses it (keeping the text sharp), and replaces the reference with the data URI. That keeps each file to roughly 60–100 KB instead of 150–250 KB. It also drops any `[![...](...)](...)` click-through wrapper, since a link to a data URI opens nothing useful.

**Placement and text**
- Write the alt text as below, before embedding.

- **Alt text**: from the matching language's `alt_*` field; for the direct route, write a meaningful one-line description in that file's language.
- **Caption**: none. The image has its title inside it, so no caption line goes under the image. If an older input has a caption line under its image, remove it.

### 5.3 Placement

Place the image at the diagram placeholder if the text has one. Otherwise, put it in a "Visual Representation" / "பட விளக்கம்" section near the content it illustrates (see section 7).

### 5.4 Image rules

1. Embed the exact image supplied, unchanged apart from the script's resizing and compression. Never invent an image or swap in a different one. If a supplied image doesn't match the topic, ask the user before going further.
2. Never replace the image with a text description.
3. Don't crop, resize or distort the image; it keeps its original aspect ratio.
4. Add no unrelated images, and never use the Tamil image in English files or the English image in Tamil files.

### 5.5 Responsive rendering

Use standard Markdown image syntax only, not inline HTML `<img>` tags. Markdown itself doesn't apply CSS.

**Note for the Roteen developers** (tell the user once, the first time): some Markdown renderers block `data:` URIs by default. One example is react-markdown on the Next.js site, whose default URL filter removes them. The renderer must allow `data:image/png` for images, or the images won't appear. The Roteen app's Markdown renderer is responsible for responsive styling, equivalent to:

```css
img { max-width: 100%; height: auto; display: block; margin: 16px auto; }
```

Images must fit phone screens without horizontal scrolling and keep their aspect ratio on phones, tablets and desktops.

## 6. Content preservation rules

This is a formatting and structuring task, NOT an educational rewriting task.

1. Preserve the meaning of all four content inputs.
2. Don't remove important educational information.
3. Don't introduce unsupported facts, or invent definitions, examples or formulas.
4. Correct obvious formatting issues. Correct spelling and grammar only where the intended meaning is clear.
5. Keep Tamil terminology and natural Tamil sentence structure.
6. Never translate English content into Tamil or Tamil into English.
7. Avoid repetition within a file.
8. Don't shorten full notes or expand short notes.
9. Keep every example, explanation, numerical value and unit.
10. Don't change the educational level or meaning.

### Full notes

Keep detailed explanations, all important examples and supporting explanations. Use appropriate subdivisions so the concepts stay clear.

### Short notes

Keep the most important exam points, definitions and formulas, concise and quick to read. Don't add content that wasn't in the short-notes input. Memory tricks in the input stay as they are.

### Exam Tips and Important Keywords (chain route)

These come from roteen-answer's shared sections, not from inputs 1–4, and must be split by language.

- **Exam tips**
  - English tips go in the English full file, as one `> **Exam Tip:**` blockquote or a short list in a blockquote.
  - The single most important tip goes in the English short file as `> **Quick Recall:**`.
  - Tamil tips go in the Tamil files the same way: `> **தேர்வு குறிப்பு:**`.
  - roteen-answer writes the Exam Tips in two parts, `## English` and `## தமிழ்`. Take each file's tips from its own language's part. If the Tamil part is missing (for example, from an older answer), leave the tips out of the Tamil files rather than translating them, and tell the user.
- **Important keywords**
  - The keywords table pairs English and Tamil. Put only the English column in the English files (as a "Key Terms" bullet list or a one-column table) and only the Tamil column in the Tamil files ("முக்கியச் சொற்கள்").
  - Never put a two-language table in any file.
- **Notes for the team**: never copy lines meant for the Roteen team into any file. This includes the "⚠️ Not verified against the prescribed textbook" flag, corrections noted from the source answer, and "(assumed)" marks. Report them to the user in the final message instead.

## 7. Structures for the four files

### The Roteen layout (all four files)

roteen-answer already writes every output in the Roteen app layout. Keep it exactly; don't reorganize it into the outlines further down.

1. **Title**: `#` title. In short files, add " – Quick Revision" / " – விரைவான மறுபார்வை".
2. **Definition**: the definition line, if any.
3. **Main section**: a `##` main section with numbered `### 1. <Item>` subsections, each with `- **Meaning:**` and `- **Example:**` bullets (Tamil: `**பொருள்:**`, `**எடுத்துக்காட்டு:**`).
4. **Memory trick**: `## Memory Trick` / `## நினைவுக் குறிப்பு`, short files only, if present.
5. `---`
6. **Visual**: `## Visual Representation` / `## பட விளக்கம்` with the embedded image line, and no caption line under it, because the image carries its own title.
7. `---`
8. **Comparison**: `## Quick Comparison` / `## விரைவான ஒப்பீடு`, a 3-column table, if present.
9. `---`
10. **Closing sections**: Formulas, Key Terms / முக்கியச் சொற்கள், and the Exam Tip / Quick Recall / தேர்வு குறிப்பு blockquote, each separated by `---`.

Never drop the Meaning/Example labels or merge the numbered items. Never move the image out of its own section. Leave out any section the input doesn't have, together with its `---`. If an input doesn't follow this layout, for example an older answer, use the outlines below instead.


These are guides, not forms to fill in. roteen-answer's full answers already have their own meaningful headings; keep those, and fit them into this outline. **Never create an empty section.** If the input has no types, no formulas or no examples, leave that section out.

### A. English Full: `[topic]_english_full.md`

```markdown
# [Topic Name]

## Definition
## Explanation            (with the answer's own ### subsections)
## Types / Classification (### 1. …, ### 2. …)
## Examples
## Visual Representation  (English image, if not already placed at a placeholder)
## Important Points
## Formulas
## Key Terms
> **Exam Tip:** …
```

### B. English Short: `[topic]_english_short.md`

```markdown
# [Topic Name] – Quick Revision

## Important Definitions
## Key Points
## Quick Comparison       (compact table, if relevant)
## Visual Representation  (English image)
## Important Formulas
## Key Terms
> **Quick Recall:** …
```

### C. Tamil Full: `[topic]_tamil_full.md`

```markdown
# [தமிழ் தலைப்பு]

## வரையறை
## விளக்கம்
## வகைகள் / பிரிவுகள்
## எடுத்துக்காட்டுகள்
## பட விளக்கம்          (Tamil image)
## முக்கிய குறிப்புகள்
## சூத்திரங்கள்
## முக்கியச் சொற்கள்
> **தேர்வு குறிப்பு:** …
```

### D. Tamil Short: `[topic]_tamil_short.md`

```markdown
# [தமிழ் தலைப்பு] – விரைவான மறுபார்வை

## முக்கிய வரையறைகள்
## முக்கிய குறிப்புகள்
## விரைவான ஒப்பீடு
## பட விளக்கம்          (Tamil image)
## முக்கிய சூத்திரங்கள்
## முக்கியச் சொற்கள்
> **தேர்வு குறிப்பு:** …
```

## 8. Quality validation

Check everything below before delivering. Fix anything that fails, and never claim a check passed if you couldn't verify it.

### Inputs
- All four text inputs are present, or the question is a language paper.
- Both images are present (only the one language's image for a language paper).

### Files
- Exactly four Markdown files per question (two for a language paper).
- Each file holds only its own language and its own note type.
- The correct image is in each file, with meaningful alt text and the exact path.

### Content
- No educational content is missing, and no unsupported facts were added.
- Formulas are plain text, with every symbol and value unchanged.
- No placeholders, team notes, two-language tables or external links remain.

### Markdown
- Headings are consistent, important terms are bold, and lists, numbering and tables are well-formed.

### Machine checks
Run these with a short script rather than by eye:
- Every file contains exactly one embedded `data:image/png;base64` image (one per question), and the data decodes to a valid image.
- No local image paths (`.png`, `.jpg`) remain.
- No `[[DIAGRAM:` placeholder remains.
- No `$` math markup remains.
- English files contain no Tamil script, ignoring the base64 data.
- Tamil files contain Tamil script, apart from formulas, symbols and units.

## 9. Deliverables

### Folder layout

**Chain route:** write the four `.md` files into the question folder `Notes/<standard>/<subject>/<folder>/` that roteen-notes gives you, named `<folder>_english_full.md`, `<folder>_english_short.md`, `<folder>_tamil_full.md` and `<folder>_tamil_short.md`. Keep each text file's image line with its relative path to `english_image.png` / `tamil_image.png`, then run `embed_images.py` on the four `.md` files only, so each one has its image inside. Never run it on the `.txt` files, and don't change, move or delete the six source files; the text files keep their paths, and the PNGs stay in the folder. roteen-notes handles delivery and the report, so only confirm the four files exist and pass the machine checks.

**Direct route:** do the work in `$ROTEEN_WORK/md/<topic>/`. Copy the two images there, write the four files with relative image references, then run `embed_images.py`. Then copy **only the four `.md` files** to `$ROTEEN_OUT/<topic>/`. The images are inside the files now, so they aren't delivered separately.

### Delivery

1. Create all four actual `.md` files, never just Markdown code in chat.
2. Share the four `.md` files so each can be downloaded separately. Don't share the images separately; they're inside the files.
3. In the chat, show a short preview of each file (its title and first few lines), and confirm the four files were made.
4. List any notes for the Roteen team, such as "not verified against textbook" flags, corrections or assumed marks.
5. Make no combined file and no extra files unless the user asks.

For a whole packet with many questions, make one folder per question, and give one short summary line per question instead of four previews each.

## 10. Core principle

**One question + four content inputs + two images = four independent Markdown files.**

The output must be professionally formatted, educationally accurate, bilingual through separate language files, exam-friendly, mobile-responsive through the app renderer, consistent across all four files, and ready for the Roteen app. Always put readability, content accuracy, correct image mapping and consistent Markdown structure first.
