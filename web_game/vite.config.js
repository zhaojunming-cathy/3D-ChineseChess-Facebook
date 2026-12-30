import { defineConfig, loadEnv } from 'vite';

function deepseekProxyPlugin(apiKeyFromEnv) {
  return {
    name: 'deepseek-local-proxy',
    configureServer(server) {
      server.middlewares.use('/api/deepseek/chat', async (req, res) => {
        if (req.method !== 'POST') {
          res.statusCode = 405;
          res.end(JSON.stringify({ error: 'Method not allowed' }));
          return;
        }
        let body = '';
        req.on('data', (chunk) => { body += chunk; });
        req.on('end', async () => {
          try {
            const payload = JSON.parse(body || '{}');
            const customKey = req.headers['x-deepseek-key'] || process.env.DEEPSEEK_API_KEY || apiKeyFromEnv || '';
            if (!customKey) {
              res.statusCode = 503;
              res.setHeader('Content-Type', 'application/json; charset=utf-8');
              res.end(JSON.stringify({ error: 'DEEPSEEK_API_KEY not configured in .env.local' }));
              return;
            }
            const upstream = await fetch('https://api.deepseek.com/chat/completions', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${customKey}`,
              },
              body: JSON.stringify({
                model: payload.model || 'deepseek-chat',
                messages: payload.messages || [],
                max_tokens: payload.max_tokens || 140,
                temperature: payload.temperature ?? 0.85,
                stream: false,
              }),
            });
            const text = await upstream.text();
            res.statusCode = upstream.status;
            res.setHeader('Content-Type', 'application/json; charset=utf-8');
            res.end(text);
          } catch (err) {
            res.statusCode = 502;
            res.setHeader('Content-Type', 'application/json; charset=utf-8');
            res.end(JSON.stringify({ error: String(err.message || err) }));
          }
        });
      });
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  return {
    plugins: [deepseekProxyPlugin(env.DEEPSEEK_API_KEY)],
    server: {
      port: 5188,
      strictPort: true,
      host: '127.0.0.1',
    },
  };
});
