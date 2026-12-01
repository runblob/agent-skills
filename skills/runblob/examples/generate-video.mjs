// Runblob: start a Kling video and poll until it is ready (Node.js 18+, no dependencies).
// RUNBLOB_API_KEY=sk-... node generate-video.mjs "Waves at sunset, slow camera push-in"

const API = "https://platform.runblob.io";
const headers = { Authorization: `Bearer ${process.env.RUNBLOB_API_KEY}`, "Content-Type": "application/json" };

async function generateVideo(prompt, { model = "kling_2.5_turbo", duration = "5", aspectRatio = "16:9", imageUrl } = {}) {
  const body = { model, prompt, duration, aspect_ratio: aspectRatio, ...(imageUrl && { image_url: imageUrl }) };
  const created = await fetch(`${API}/v1/kling/generate`, { method: "POST", headers, body: JSON.stringify(body) });
  if (!created.ok) throw new Error(`create failed: ${created.status} ${await created.text()}`);
  const { generation_id: id } = await created.json();

  const deadline = Date.now() + 25 * 60 * 1000; // videos can take 20+ minutes
  while (Date.now() < deadline) {
    const s = await (await fetch(`${API}/v1/kling/generations/${id}`, { headers })).json();
    if (s.status === "completed") return s.video_url;
    if (s.status === "failed") throw new Error(s.message || "TASK_FAILED"); // refunded automatically
    await new Promise((r) => setTimeout(r, 20_000));
  }
  throw new Error(`generation ${id} still running; check it later instead of creating a new one`);
}

console.log(await generateVideo(process.argv.slice(2).join(" ") || "Waves at sunset, slow camera push-in"));
