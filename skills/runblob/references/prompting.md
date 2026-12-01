# Prompting for better results and fewer refusals

## Structure of a good image prompt

`subject + action/pose + setting + composition/camera + lighting + style + details that must be exact`

> A ceramic coffee mug with the text "MORNING" in bold serif letters, on a wooden table by a window,
> top-down shot, soft morning light, minimal product photography, white background blur.

- Be concrete: materials, colors, counts, positions ("on the left", "in the foreground").
- Text in the image: put the exact text in quotes and keep it short; Nano Banana Pro and ChatGPT Image
  handle text best.
- Write the prompt as an instruction describing the picture, not as a question or a conversation.
- One image = one idea. Split complex scenes into several generations or use references.

## Editing with reference images

- Refer to references explicitly: "Use the person from image 1 and the jacket from image 2; keep the face
  and hair exactly as in image 1."
- Say what must stay unchanged and what must change.
- Use clear, well-lit references; crop them to the relevant subject. Order matters: list the main subject first.
- Identity consistency varies from run to run; for important work generate 2–4 variants and pick the best.

## Video prompts (Kling)

`subject + motion + camera movement + environment + mood`, one main action per clip:

> A red sports car drives along a coastal road at sunset, camera tracking from the side, waves crashing
> below, warm cinematic light.

- Describe motion and camera explicitly ("slow push-in", "orbit", "handheld"); static descriptions give
  static clips.
- From a photo: describe what moves; the image defines the look.
- Longer clips (Kling 4.0 up to 30 s) work best with a simple continuous action.

## Avoiding content refusals

Models decline sexual content, minors in any sensitive context, graphic violence, self-harm, hate, real
people in compromising or deceptive situations, and recognizable brands / copyrighted characters.

- Run `POST /v1/gemini/prompt-check` (or the MCP tool `check_prompt`) on user-written prompts.
- Prefer neutral wording for fashion and fitness ("athletic wear", "studio portrait") over explicit terms.
- Replace brand and character names with descriptions ("a red soda can", "a cartoon mouse").
- A refusal for the same input repeats: change the prompt or references instead of retrying.
