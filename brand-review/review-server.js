'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const root = path.resolve(__dirname, '..');
const host = '127.0.0.1';
const port = 18743;
const page = `http://${host}:${port}/brand-review/REVIEW.html`;
const types = {
  '.html': 'text/html; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.pdf': 'application/pdf',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  '.zip': 'application/zip'
};
const allowed = new Set(['brand-review', 'source-brand-kits', 'brand-system', 'social-banners', 'v2', 'v4', 'archive', 'downloads']);

const server = http.createServer((req, res) => {
  if (!['GET', 'HEAD'].includes(req.method)) { res.writeHead(405, { Allow: 'GET, HEAD' }); res.end(); return; }
  if (req.url === '/__brand_review_health') {
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(JSON.stringify({ service: 'vtru-brand-review', root, allowsV4: true }));
    return;
  }
  let pathname;
  try { pathname = decodeURIComponent(new URL(req.url, page).pathname); }
  catch { res.writeHead(400); res.end('Invalid URL'); return; }
  const parts = pathname.split('/');
  if (!allowed.has(parts[1]) || parts.some(p => p === '..' || p === '.' || p.includes('\\') || p.includes('\0'))) {
    res.writeHead(403); res.end('Forbidden'); return;
  }
  const file = path.resolve(root, '.' + pathname);
  const relative = path.relative(root, file);
  if (relative.startsWith('..' + path.sep) || path.isAbsolute(relative)) { res.writeHead(403); res.end('Forbidden'); return; }
  fs.stat(file, (error, stat) => {
    if (error || !stat.isFile()) { res.writeHead(404); res.end('File not found'); return; }
    res.writeHead(200, { 'Content-Type': types[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Content-Length': stat.size, 'Cache-Control': 'no-cache', 'X-Content-Type-Options': 'nosniff' });
    if (req.method === 'HEAD') { res.end(); return; }
    const stream = fs.createReadStream(file);
    stream.on('error', error => { console.error(`Cannot read ${file}: ${error.message}`); res.destroy(error); });
    stream.pipe(res);
  });
});
function openBrowser() {
  if (process.argv.includes('--no-open')) return;
  const opener = spawn('rundll32.exe', ['url.dll,FileProtocolHandler', page], { stdio: 'ignore' });
  opener.on('error', error => console.error(`Could not open your browser: ${error.message}\nOpen ${page} manually.`));
  opener.on('exit', code => { if (code !== 0) console.error(`Could not open your browser (exit ${code}). Open ${page} manually.`); });
}
server.on('error', error => {
  if (error.code !== 'EADDRINUSE') { console.error(`Review server failed: ${error.message}`); process.exitCode = 1; return; }
  const check = http.get(`http://${host}:${port}/__brand_review_health`, res => {
    let data = '';
    res.setEncoding('utf8');
    res.on('data', chunk => { data += chunk; });
    res.on('end', () => {
      try {
        const info = JSON.parse(data);
        if (res.statusCode !== 200 || info.service !== 'vtru-brand-review' || info.root !== root) throw new Error('Different server');
        if (!info.allowsV4) {
          console.error('An older review server is running. Close its server window, then run START-REVIEW.cmd again to enable V4 previews.');
          process.exitCode = 1;
          return;
        }
        console.log(`The review server is already running at ${page}`);
        openBrowser();
      } catch {
        console.error(`Port ${port} is already in use by another server. Stop it and run START-REVIEW.cmd again.`);
        process.exitCode = 1;
      }
    });
  });
  check.setTimeout(3000, () => check.destroy(new Error('Timed out checking the existing server')));
  check.on('error', error => { console.error(`Port ${port} is in use, but its server could not be verified: ${error.message}`); process.exitCode = 1; });
});
server.listen(port, host, () => {
  console.log(`VTRU review: ${page}`);
  console.log(`Serving repository: ${root}`);
  console.log('Keep this window open while reviewing. Press Ctrl+C to stop the server.');
  openBrowser();
});
