// Runs after `npm run build` (see package.json): puts the title, description and share
// preview of /en and /de into their language.

const fs = require('fs');
const path = require('path');
const texts = require('./index-texts');

const SITE_URL = 'https://alisios-canarios.netlify.app/';
const root = path.join(__dirname, '..', 'dist', 'frontend', 'browser');

// Fails the build when a tag is not there, so a change to index.html cannot silently
// leave a language with the Spanish text.
function replaceTag(html, pattern, value) {
  if (!pattern.test(html)) {
    throw new Error(`index.html has no match for ${pattern}`);
  }
  return html.replace(pattern, (_match, before, after) => `${before}${value}${after}`);
}

const metaContent = (attribute) => new RegExp(`(<meta ${attribute} content=")[^"]*(")`);

for (const [language, text] of Object.entries(texts)) {
  const file = path.join(root, language, 'index.html');
  let html = fs.readFileSync(file, 'utf8');
  html = replaceTag(html, /(<title>)[^<]*(<\/title>)/, text.title);
  html = replaceTag(html, metaContent('name="description"'), text.description);
  html = replaceTag(html, metaContent('property="og:locale"'), text.ogLocale);
  html = replaceTag(html, metaContent('property="og:url"'), `${SITE_URL}${language}/`);
  html = replaceTag(html, metaContent('property="og:title"'), text.title);
  html = replaceTag(html, metaContent('property="og:description"'), text.description);
  html = replaceTag(html, metaContent('property="og:image:alt"'), text.imageAlt);
  fs.writeFileSync(file, html);
}
console.log(`Localized index.html for ${Object.keys(texts).join(', ')}`);
