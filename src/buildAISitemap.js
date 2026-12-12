export function buildAISitemap() {
  const timestamp = new Date().toISOString();

  return `
# AI Sitemap
Generated at: ${timestamp}

https://example.com/
https://example.com/about
https://example.com/contact
`;
}
