import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// lead-submit.js는 전역 스크립트라 window를 흉내 내어 불러옵니다.
function load(fetchStub) {
  const calls = [];
  const window = {};
  const sandbox = {
    window,
    fetch: (url, init) => { calls.push({url, init}); return fetchStub(); },
    setTimeout, clearTimeout, AbortController
  };
  const src = readFileSync(new URL('../shareal/js/lead-submit.js', import.meta.url), 'utf8');
  new Function(...Object.keys(sandbox), src)(...Object.values(sandbox));
  return {saveLead: window.saveLead, calls};
}
const ok = () => Promise.resolve({ok: true});

test('전화번호가 잘못되면 요청을 보내지 않고 false', async () => {
  const {saveLead, calls} = load(ok);
  for (const bad of ['', '0212345678', '010123', undefined, '02-811-2114']) {
    assert.equal(await saveLead({client_name: '홍길동', client_phone: bad}), false);
  }
  assert.equal(calls.length, 0);
});

test('전화번호의 하이픈·공백을 지우고 숫자만 보낸다', async () => {
  const {saveLead, calls} = load(ok);
  assert.equal(await saveLead({source: 'homebiz', client_name: '홍길동', client_phone: '010-9125-2285'}), true);
  assert.equal(JSON.parse(calls[0].init.body).client_phone, '01091252285');
});

test('빈 값은 보내지 않고 동의는 항상 참으로 넣는다', async () => {
  const {saveLead, calls} = load(ok);
  await saveLead({source: 'arkone', client_name: ' 홍길동 ', client_phone: '01091252285',
                  memo: '   ', price: '3억', kind: undefined});
  const body = JSON.parse(calls[0].init.body);
  assert.deepEqual(Object.keys(body).sort(),
    ['client_name', 'client_phone', 'consent', 'price', 'source'].sort());
  assert.equal(body.consent, true);
  assert.equal(body.client_name, '홍길동');
});

test('손님이 채운 status·staff_memo는 넘기지 않는다', async () => {
  const {saveLead, calls} = load(ok);
  await saveLead({source: 'homebiz', client_name: '홍길동', client_phone: '01091252285',
                  status: 'done', staff_memo: '주입 시도', id: 'x'});
  const body = JSON.parse(calls[0].init.body);
  assert.equal('status' in body, false);
  assert.equal('staff_memo' in body, false);
  assert.equal('id' in body, false);
});

test('서버 오류나 네트워크 실패에도 예외 없이 false', async () => {
  for (const stub of [() => Promise.resolve({ok: false}), () => Promise.reject(new Error('offline'))]) {
    const {saveLead} = load(stub);
    assert.equal(await saveLead({source: 'homebiz', client_name: '홍길동', client_phone: '01091252285'}), false);
  }
});
