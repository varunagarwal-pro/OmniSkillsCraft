// OpenCode plugin: registers the folder skills/ with OpenCode 1 and 2. It adds nothing to your messages.
// The way both versions register skills was learned from the SuperPowers plugin by Jesse Vincent (MIT).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const skillsDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../skills');

function readSkills() {
  return fs.readdirSync(skillsDir, { withFileTypes: true }).flatMap((entry) => {
    const file = path.join(skillsDir, entry.name, 'SKILL.md');
    // One skill that cannot be read must not take the others with it.
    try {
      if (!entry.isDirectory() || !fs.existsSync(file)) return [];
      const parts = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n').match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
      if (!parts) return [];
      const line = parts[1].match(/^description: *(.*)$/m);
      const raw = line ? line[1].trim() : '';
      // OpenCode documents no switch for manual-only skills: their description starts with "Manual-only:".
      return [{ id: entry.name, name: entry.name, description: raw.startsWith('"') ? JSON.parse(raw) : raw, path: file, content: parts[2] }];
    } catch (error) {
      console.error(`[omniskillscraft] ${entry.name} was skipped:`, error);
      return [];
    }
  });
}

// OpenCode 1: add the folder to the skill paths
export const OmniSkillsCraft = async () => ({
  config: async (config) => {
    if (Array.isArray(config.skills)) return; // OpenCode 2 uses setup()
    config.skills = config.skills || {};
    config.skills.paths = config.skills.paths || [];
    if (!config.skills.paths.includes(skillsDir)) config.skills.paths.push(skillsDir);
  },
});

// OpenCode 2: add every skill. One that is refused must not stop the others.
async function setup(ctx) {
  if (typeof ctx?.skill?.transform !== 'function') return;
  const skills = readSkills();
  await ctx.skill.transform((draft) => {
    for (const skill of skills) {
      try {
        draft.add(skill);
      } catch (error) {
        console.error(`[omniskillscraft] ${skill.id} was refused:`, error);
      }
    }
  });
}

export default { id: 'omniskillscraft', server: OmniSkillsCraft, setup };
