// 几何自检：把 HTML 里的 MODEL 块抽出来，在 Node 里离线复算断言。
// 用法： node selftest.mjs <file.html>
// 退出码 0 = 全部通过，1 = 有失败项。
import fs from 'node:fs';

const file = process.argv[2];
if (!file) {
  console.error('用法: node selftest.mjs <file.html>');
  process.exit(2);
}

const html = fs.readFileSync(file, 'utf8');
const m = html.match(/\/\* ---- MODEL START ---- \*\/([\s\S]*?)\/\* ---- MODEL END ---- \*\//);
if (!m) {
  console.error('❌ 没找到 MODEL 块（需要 /* ---- MODEL START ---- */ ... /* ---- MODEL END ---- */）');
  process.exit(2);
}

const code = m[1];
let MODEL;
try {
  MODEL = new Function(code + '\n;return MODEL;')();
} catch (e) {
  console.error('❌ MODEL 块无法执行：' + e.message);
  process.exit(2);
}

const tests = MODEL.tests || [];
if (!tests.length) {
  console.error('❌ MODEL.tests 为空。几何题必须至少写 2 条断言，否则不许交付。');
  process.exit(2);
}

const defaults = {};
(MODEL.params || []).forEach(p => { defaults[p.key] = p.value; });

let bad = 0;
console.log(`\n题目：${MODEL.title || '(未命名)'}`);
console.log('─'.repeat(64));
for (const tc of tests) {
  let pass = false;
  let detail = tc.expect || '';
  try {
    const params = Object.assign({}, defaults, tc.params || {});
    const q = tc.q != null
      ? MODEL.questions[tc.q]
      : (tc.qid ? MODEL.questions.find(x => x.id === tc.qid) : MODEL.questions[0]);
    const scene = MODEL.compute(params, q);
    pass = !!tc.check(scene, params);
  } catch (e) {
    pass = false;
    detail = 'ERROR: ' + e.message;
  }
  if (!pass) bad++;
  console.log(`${pass ? '✓' : '✗'} ${tc.name}${detail ? '  → ' + detail : ''}`);
}
console.log('─'.repeat(64));

// 额外体检：参数范围是否非空、关键状态是否落在范围内
const p0 = MODEL.params && MODEL.params[0];
if (p0) {
  if (!(p0.max > p0.min)) {
    console.log('✗ 参数范围为空：' + JSON.stringify(p0));
    bad++;
  }
  if (p0.value < p0.min || p0.value > p0.max) {
    console.log(`✗ 初值 ${p0.value} 超出 [${p0.min}, ${p0.max}]`);
    bad++;
  }
  for (const k of (MODEL.keyStates || [])) {
    const v = k.params && k.params[p0.key];
    if (v != null && (v < p0.min - 1e-9 || v > p0.max + 1e-9)) {
      console.log(`✗ 关键位置「${k.label}」的参数 ${v} 超出范围 [${p0.min}, ${p0.max}]`);
      bad++;
    }
  }
}

console.log(bad ? `\n❌ ${bad} 项未通过` : `\n✅ 全部通过（${tests.length} 项断言）`);
process.exit(bad ? 1 : 0);
