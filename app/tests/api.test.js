import assert from 'node:assert/strict';
import { once } from 'node:events';
import { before, after, test } from 'node:test';
import { createApp } from '../src/app.js';

let server;
let base;
before(async () => {
  server = createApp().listen(0, '127.0.0.1');
  await once(server, 'listening');
  base = 'http://127.0.0.1:' + server.address().port;
});
after(async () => {
  if (server) await new Promise(resolve => server.close(resolve));
});

function post(body, type = 'application/json') {
  return fetch(base + '/api/findings', {
    method: 'POST', headers: { 'Content-Type': type }, body
  });
}

test('health endpoint returns OK', async () => {
  const res = await fetch(base + '/health');
  assert.equal(res.status, 200);
  assert.equal(res.headers.get('x-content-type-options'), 'nosniff');
  assert.deepEqual(await res.json(), { status: 'ok' });
});

test('create a finding and read it through both resource endpoints', async () => {
  const res = await post(JSON.stringify({ title: '  Missing header  ', severity: 'low' }));
  assert.equal(res.status, 201);
  const item = await res.json();
  assert.ok(item.id);
  assert.deepEqual(item, { id: item.id, title: 'Missing header', severity: 'low' });
  assert.equal(res.headers.get('location'), '/api/findings/' + item.id);
  const detail = await fetch(base + res.headers.get('location'));
  assert.equal(detail.status, 200);
  assert.deepEqual(await detail.json(), item);
  const list = await fetch(base + '/api/findings');
  assert.equal(list.status, 200);
  assert.equal(list.headers.get('x-content-type-options'), 'nosniff');
  assert.deepEqual(await list.json(), [item]);
});

for (const [label, payload] of [
  ['empty title', { title: '   ', severity: 'low' }],
  ['long title', { title: 'x'.repeat(201), severity: 'high' }],
  ['unknown severity', { title: 'Example', severity: 'unknown' }],
  ['missing severity', { title: 'Example' }]
]) {
  test('rejects ' + label, async () => {
    const res = await post(JSON.stringify(payload));
    assert.equal(res.status, 400);
    assert.ok((await res.json()).error);
  });
}

for (const [label, body, type, status] of [
  ['malformed JSON', '{', 'application/json', 400],
  ['plain text', 'sample', 'text/plain', 415],
  ['oversized body', JSON.stringify({ title: 'x'.repeat(20000) }), 'application/json', 413]
]) {
  test('rejects ' + label, async () => {
    const res = await post(body, type);
    assert.equal(res.status, status);
    assert.ok((await res.json()).error);
  });
}

test('returns JSON 404 for an unknown finding', async () => {
  const res = await fetch(base + '/api/findings/absent');
  assert.equal(res.status, 404);
  assert.ok((await res.json()).error);
});
