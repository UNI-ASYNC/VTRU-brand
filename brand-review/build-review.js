'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { execFileSync } = require('child_process');

const root = path.resolve(__dirname, '..');
const slash = p => p.split(path.sep).join('/');
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const write = (name, data) => fs.writeFileSync(path.join(__dirname, name), JSON.stringify(data, null, 2) + '\n');
const files = [];
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (dir === root && ['.git', '.vscode', 'brand-review'].includes(entry.name)) continue;
    const full = path.join(dir, entry.name);
    if (entry.isSymbolicLink()) throw new Error(`Unexpected symlink: ${full}`);
    if (entry.isDirectory()) walk(full);
    else if (entry.isFile()) {
      const bytes = fs.readFileSync(full);
      files.push({ path: slash(path.relative(root, full)), bytes: bytes.length, sha256: hash(bytes) });
    }
  }
}
walk(root);
files.sort((a, b) => a.path.localeCompare(b.path));
const archives = JSON.parse(execFileSync('powershell.exe', ['-NoProfile', '-File', path.join(__dirname, 'scan-archives.ps1')], { encoding: 'utf8', maxBuffer: 40 * 1024 * 1024 }).replace(/^\uFEFF/, ''));
const byHash = new Map();
for (const f of files) {
  if (!byHash.has(f.sha256)) byHash.set(f.sha256, []);
  byHash.get(f.sha256).push(f.path);
}
for (const m of archives) m.identicalLoosePaths = byHash.get(m.sha256) || [];
const brands = [
  { id: 'vitruveo', name: 'Vitruveo', colors: ['#FF00FF', '#00FFFF', '#000000'] },
  { id: 'verticalfoundation', name: 'Vertical Foundation', colors: ['#C2D3C7', '#949F9C', '#7C8280', '#D5E2D8'] },
  { id: 'pretrend', name: 'PreTrend', colors: ['#7ABE4D', '#A5D03F', '#509B7C', '#0057D6'] },
  { id: 'aiwars', name: 'AI Wars', colors: ['#0B5CFF', '#060B14'] },
  { id: 'vtruscope', name: 'VTRU Scope', colors: ['#FF00FF', '#00FFFF', '#FFFFFF'] }
];
const original = brands.map(b => {
  const zip = files.find(f => f.path === `source-brand-kits/${b.id}-brandkit.zip`);
  const members = archives.filter(m => m.archive === zip.path);
  const originals = files.filter(f => f.path.startsWith(`source-brand-kits/unpacked/${b.id}/`));
  if (members.length !== 14 || originals.length !== 14 || members.some(m => !originals.some(f => f.path.endsWith('/' + m.member) && f.sha256 === m.sha256))) throw new Error(`Source kit mismatch: ${b.name}`);
  return { ...b, zip, files: originals, archiveMembers: members, paletteEvidence: 'BRAND-COLORS.md', typography: 'Original lettering is artwork; no standalone font or typography specification supplied in this kit.' };
});

function brandOf(s) {
  s = s.toLowerCase().replace(/[^a-z0-9]/g, '');
  if (s.includes('ecosystem') || s.includes('fivebrand') || s.includes('fourbrand')) return 'Ecosystem';
  for (const b of brands) if (s.includes(b.id)) return b.name;
  return 'Shared / Other';
}
function classify(p) {
  const parts = p.split('/');
  if (parts[0] === 'source-brand-kits' && parts[1] === 'unpacked') return { version: 'Original source kits', brand: brandOf(parts[2]), collection: 'Supplied marks', base: parts.slice(0, 3).join('/') };
  if (parts[0] === 'brand-system' && /^0[1-5]-/.test(parts[1])) return { version: 'V1 brand system', brand: brandOf(parts[1]), collection: parts[2], base: parts.slice(0, 3).join('/') };
  if (parts[0] === 'brand-system' && parts[1] === '06-Ecosystem-Wide') return { version: 'V1 brand system', brand: 'Ecosystem', collection: parts[2], base: parts.slice(0, 3).join('/') };
  if (parts[0] === 'social-banners' && /^0[1-7]-/.test(parts[1])) return { version: 'V1 neon social banners', brand: brandOf(parts[1]), collection: parts[1].slice(3) + ' — all platforms', base: parts.slice(0, 2).join('/') };
  if (parts[0] === 'v2' && parts[1] === 'social-templates') return { version: 'V2 social templates', brand: brandOf(parts[2]), collection: parts[2].slice(3) + ' — all platforms', base: parts.slice(0, 3).join('/') };
  if (parts[0] === 'v2' && parts[1] === 'supplemental') return { version: 'V2 supplemental', brand: brandOf(parts[2]), collection: parts[3], base: parts.slice(0, 4).join('/') };
  if (parts[0] === 'v4' && parts[1] === 'brands' && ['neon-banners', 'social-templates', 'supplemental', 'discord'].includes(parts[3])) {
    const discord = parts[3] === 'discord';
    const base = parts.slice(0, discord ? 5 : 4).join('/');
    const collection = discord ? `Discord — ${parts[4]}` : parts[3];
    return { version: 'V4 review drafts', brand: brandOf(parts[2]), collection, base };
  }
  if (parts[0] === 'v4' && parts[1] === 'ecosystem' && ['neon-banners', 'social-templates'].includes(parts[3])) {
    return { version: 'V4 review drafts', brand: 'Ecosystem', collection: `${parts[2]} — ${parts[3]}`, base: parts.slice(0, 4).join('/') };
  }
  if (parts[0] === 'archive' && /^discord-volume-[23]$/.test(parts[2] || '')) return { version: 'Withdrawn Discord ' + parts[2].replace('discord-', ''), brand: brandOf(parts[3]), collection: 'Complete Discord ' + parts[2].replace('discord-', ''), base: parts.slice(0, 4).join('/'), withdrawn: true };
  if (['brand-system', 'social-banners', 'v2'].includes(parts[0])) return { version: parts[0] + ' supporting material', brand: brandOf(p), collection: parts.slice(0, -1).join(' / '), base: parts.slice(0, -1).join('/'), supporting: true };
  return null;
}
const imageExt = new Set(['.png', '.svg', '.jpg', '.jpeg', '.gif']);
const visualExt = new Set([...imageExt, '.pdf', '.docx']);
const sets = new Map();
for (const f of files) {
  const ext = path.posix.extname(f.path).toLowerCase();
  if (!visualExt.has(ext)) continue;
  const info = classify(f.path);
  if (!info) continue;
  // Contact sheets are previews/supporting material, not extra production designs.
  if (/\/sheets\//.test(f.path)) { info.collection += ' — contact sheets'; info.base += '/sheets'; info.supporting = true; }
  const setId = info.supporting ? info.base + '::' + info.brand : info.base;
  if (!sets.has(setId)) sets.set(setId, { id: setId, ...info, items: [] });
  let name = path.posix.basename(f.path, ext).replace(/-300dpi$/i, '');
  // Volume 3 uses the same filename for source, emoji and sticker exports.
  let key = info.version.startsWith('Withdrawn Discord volume-3') ? name : slash(path.posix.relative(info.base, path.posix.dirname(f.path))) + '/' + name;
  if (info.version.startsWith('Withdrawn Discord volume-2')) key = name;
  const set = sets.get(setId);
  let item = set.items.find(i => i.key === key);
  if (!item) { item = { id: setId + '::' + key, key, name, files: [] }; set.items.push(item); }
  item.files.push({ ...f, type: ext.slice(1) });
}
const allSets = [...sets.values()].sort((a, b) => a.brand.localeCompare(b.brand) || a.version.localeCompare(b.version) || a.collection.localeCompare(b.collection));
for (const set of allSets) for (const item of set.items) {
  item.files.sort((a, b) => a.path.localeCompare(b.path));
  const priority = f => ({ png: 0, gif: 1, jpg: 0, jpeg: 0, svg: 2, pdf: 3, docx: 4 }[f.type]);
  item.preview = [...item.files].sort((a, b) => priority(a) - priority(b)).find(f => imageExt.has('.' + f.type))?.path || null;
  item.archiveCopies = archives.filter(m => item.files.some(f => f.sha256 === m.sha256)).map(m => `${m.archive}::${m.member}`);
}
const duplicateGroups = [...byHash.entries()].filter(([, p]) => p.length > 1).map(([sha256, paths]) => ({ sha256, paths }));
const unmatchedVisualArchiveMembers = archives.filter(m => visualExt.has(path.posix.extname(m.member).toLowerCase()) && !m.identicalLoosePaths.length);
const previewLimitations = {
  docxFiles: files.filter(f => f.path.toLowerCase().endsWith('.docx')).map(f => f.path),
  pdfFiles: files.filter(f => f.path.toLowerCase().endsWith('.pdf')).map(f => f.path),
  pdfOnlyItems: allSets.flatMap(s => s.items.filter(i => !i.preview).flatMap(i => i.files.map(f => f.path))),
  fonts: files.filter(f => f.path.toLowerCase().endsWith('.ttf')).map(f => f.path)
};
const inventory = { schema: 1, generatedAt: new Date().toISOString(), scope: 'All regular repository files outside .git, .vscode and brand-review, including all ZIP members', files, archiveMembers: archives, duplicateGroups, sets: allSets, unmatchedVisualArchiveMembers, previewLimitations };
write('ORIGINAL-ASSETS.json', { schema: 1, brands: original });
write('MASTER-INVENTORY.json', inventory);
if (!fs.existsSync(path.join(__dirname, 'APPROVED-SETS.json'))) write('APPROVED-SETS.json', { schema: 1, description: 'Baseline only; no documented owner approvals identified. Export review decisions from the gallery.', sets: [] });
if (!fs.existsSync(path.join(__dirname, 'CORRECTION-REGISTER.json'))) write('CORRECTION-REGISTER.json', { schema: 1, description: 'Baseline known issues; per-set and per-item decisions are exported from the gallery.', knownIssues: [{ status: 'withdrawn', paths: ['archive/superseded-discord/discord-volume-2', 'archive/superseded-discord/discord-volume-3'], evidence: 'archive/superseded-discord/README.md', note: 'Unverified or inaccurate colors; possible invented marks.' }, { status: 'rejected decorative additions', evidence: 'README.md', note: 'Unsolicited AI network boxes, orbital illustrations and similar filler; exact affected assets require review.' }], decisions: [] });
require('./render-review.js');
const counts = {};
for (const s of allSets) {
  const k = `${s.brand} | ${s.version} | ${s.collection}`;
  counts[k] = { designs: s.items.length, files: s.items.reduce((n, i) => n + i.files.length, 0), supporting: !!s.supporting };
}
console.log(JSON.stringify({ files: files.length, archives: new Set(archives.map(a => a.archive)).size, archiveMembers: archives.length, sets: allSets.length, items: allSets.reduce((n, s) => n + s.items.length, 0), unmatchedVisualArchiveMembers: unmatchedVisualArchiveMembers.length, counts }, null, 2));
