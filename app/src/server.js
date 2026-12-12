import { createApp } from './app.js';

const port = Number(process.env.PORT ?? 3000);
const server = createApp().listen(port, '127.0.0.1', () => {
  console.log('Findings API listening at http://127.0.0.1:' + server.address().port);
});
