import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

// Pembaca .env minimal agar tidak perlu dependensi.
const file = path.join(ROOT, '.env');
if (fs.existsSync(file)) {
  for (const line of fs.readFileSync(file, 'utf8').split('\n')) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m && !(m[1] in process.env)) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
}

export const cfg = () => ({
  port: Number(process.env.PORT) || 3000,
  anthropicKey: process.env.ANTHROPIC_API_KEY || '',
  model: process.env.CLAUDE_MODEL || 'claude-sonnet-5-5',
  notionToken: process.env.NOTION_TOKEN || '',
  profileDb: process.env.NOTION_PROFILE_DB || '',
  occasionDb: process.env.NOTION_OCCASION_DB || '',
  feedbackDb: process.env.NOTION_FEEDBACK_DB || '',
  digestDb: process.env.NOTION_DIGEST_DB || '',
  digestHour: process.env.DIGEST_HOUR === '' || process.env.DIGEST_HOUR == null ? null : Number(process.env.DIGEST_HOUR),
});
