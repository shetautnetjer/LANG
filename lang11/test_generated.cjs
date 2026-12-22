// Run saved snapshot tests against the clean program and both seeded regressions.
const {evaluate}=require('./runner.cjs');
const assert=require('node:assert/strict');
const rows=[...require('./garden.json'),...require('./travel.json')];
for(const [policy,count] of [['guard',24],['boros',20]]){
  const tests=require('./'+policy+'-tests.json');
  assert.equal(new Set(tests.map(t=>t.id)).size,tests.length);
  const failures=[];
  for(const t of tests){
    const row=rows.find(r=>r.id===t.id);
    assert.equal(evaluate(row,t.input,'base').output,t.expected);
    for(const op of ['edit','delete']){
      try{if(evaluate(row,t.input,op).output!==t.expected)failures.push([t.id,op]);}
      catch(e){if(e.message!=='missing')throw e; failures.push([t.id,op]);}
    }
  }
  assert.equal(failures.length,count);
  console.log(policy,tests.length,'baseline passes, detected',count,'mutations');
}
