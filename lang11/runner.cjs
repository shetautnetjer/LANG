// Only reviewed synthetic expressions from FORMAT.md. No eval or fixture code loading.
const fs=require('node:fs'), assert=require('node:assert/strict');

function evaluate(r,input,mutation){
  const reads=[];
  if(input!==r.input)return {output:'default',reads};
  const tokens=r.body.match(/'[^']*'|[a-z]+|[()+]/g);
  assert.equal(tokens.join('').replaceAll(' ',''),r.body.replaceAll(' ',''));
  let i=0;
  function expr(){
    let result=term();
    while(tokens[i]==='+'){i++; result+=term()}
    return result;
  }
  function term(){
    const op=tokens[i++];
    if(op.startsWith("'"))return op.slice(1,-1);
    assert(['read','lookup'].includes(op));
    assert.equal(tokens[i++],'(');
    const arg=expr();
    assert.equal(tokens[i++],')');
    const key=op==='lookup'?r.registry[arg]:arg;
    assert.match(key,/^[a-z]+$/); reads.push(key);
    if(key===r.changed && mutation==='delete')throw Error('missing');
    return key===r.changed && mutation==='edit'?'changed:'+key:'base:'+key;
  }
  const output=expr();assert.equal(i,tokens.length);
  return {output,reads};
}
function probe(rows){return rows.map(r=>{
  const baseline=evaluate(r,r.input,'base');
  for (const op of ['edit','delete']) assert.equal(evaluate(r,'default',op).output,'default');
  const fails=[];
  for(const op of ['edit','delete']){
    try {if(evaluate(r,r.input,op).output!==baseline.output)fails.push(op)}
    catch(e){if(e.message!=='missing')throw e; fails.push(op)}
  }
  return {...baseline,fails};
});
}
if(require.main!==module){module.exports={evaluate};}
else if(process.argv.includes('--warm')){
  const lines=require('node:readline').createInterface({input:process.stdin});
  lines.on('line',line=>console.log(JSON.stringify(probe(JSON.parse(line)))));
}else console.log(JSON.stringify(probe(JSON.parse(fs.readFileSync(0,'utf8')))));
