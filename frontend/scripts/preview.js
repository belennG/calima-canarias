// Serves the last production build at http://localhost:4200 with every language, which
// `ng serve` cannot do: it builds one language at a time. Follows public/_redirects.

const fs = require('fs');
const http = require('http');
const path = require('path');

const PORT = 4200; // the origin the local API accepts (CORS_ORIGINS)
const root = path.join(__dirname, '..', 'dist', 'frontend', 'browser');
const CONTENT_TYPES = {
  '.css': 'text/css',
  '.html': 'text/html; charset=utf-8',
  '.ico': 'image/x-icon',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
};

function fileFor(url) {
  const pathname = decodeURIComponent(new URL(url, 'http://localhost').pathname);
  const file = path.join(root, pathname);
  if (file.startsWith(root + path.sep) && fs.existsSync(file) && fs.statSync(file).isFile()) {
    return file;
  }
  const language = /^\/(en|de)(\/|$)/.exec(pathname)?.[1] ?? '';
  return path.join(root, language, 'index.html');
}

http
  .createServer((request, response) => {
    const file = fileFor(request.url);
    response.setHeader(
      'Content-Type',
      CONTENT_TYPES[path.extname(file)] ?? 'application/octet-stream',
    );
    fs.createReadStream(file)
      .on('error', () => response.writeHead(404).end('Run `npm run build` first'))
      .pipe(response);
  })
  .listen(PORT, 'localhost', () => console.log(`http://localhost:${PORT}`));
