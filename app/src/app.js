import { randomUUID } from 'node:crypto';
import { STATUS_CODES } from 'node:http';
import express from 'express';
import helmet from 'helmet';

const severities = new Set(['low', 'medium', 'high', 'critical']);

export function createApp() {
  const app = express();
  const findings = new Map();
  app.disable('x-powered-by');
  app.use(helmet.xContentTypeOptions());

  app.get('/health', (_req, res) => res.json({ status: 'ok' }));

  app.get('/api/findings', (_req, res) => res.json([...findings.values()]));

  app.get('/api/findings/:id', (req, res) => {
    const finding = findings.get(req.params.id);
    if (!finding) return res.status(404).json({ error: 'Finding not found' });
    res.json(finding);
  });

  app.post('/api/findings', express.json({ limit: '16kb' }), (req, res) => {
    if (!req.is('application/json')) {
      return res.status(415).json({ error: 'Expected application/json' });
    }
    const { title, severity } = req.body ?? {};
    if (typeof title !== 'string' || !title.trim() || title.trim().length > 200) {
      return res.status(400).json({ error: 'Title must contain 1 to 200 characters' });
    }
    if (!severities.has(severity)) {
      return res.status(400).json({ error: 'Severity must be low, medium, high or critical' });
    }
    const finding = { id: randomUUID(), title: title.trim(), severity };
    findings.set(finding.id, finding);
    res.location('/api/findings/' + finding.id).status(201).json(finding);
  });

  app.use((_req, res) => res.status(404).json({ error: 'Route not found' }));
  app.use((err, _req, res, next) => {
    if (res.headersSent) return next(err);
    const status = err.status >= 400 && err.status < 500 ? err.status : 500;
    res.status(status).json({ error: STATUS_CODES[status] });
  });
  return app;
}
