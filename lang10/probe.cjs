// Run only the three reviewed, local test programs. Observe synchronous JSON reads.
const fs=require('node:fs'), path=require('node:path');
const folder=process.argv[2], read=fs.readFileSync;
let observed=[];
fs.readFileSync=function(p,...args){
  if(typeof p==='string' && path.dirname(p)===folder && p.endsWith('.json')) observed.push(path.basename(p));
  return read.call(this,p,...args);
};
const results={};
let mod;
try {mod=require(path.join(folder,'main.js'))}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e}
for(const key of process.argv.slice(3)){
  observed=[];
  try{results[key]={value:mod?mod[key]():null,reads:observed}}
  catch(e){if(e.code!=='ENOENT')throw e;results[key]={value:null,reads:observed}}
}
console.log(JSON.stringify(results));
