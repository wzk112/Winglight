// Node.js 22+ with Khronos gltf-validator. Input files are read-only and must be self-contained.
import fs from 'node:fs';
import path from 'node:path';
import validator from 'gltf-validator';

const inputs = new Set();
for (const arg of process.argv.slice(2)) {
  const files = fs.existsSync(arg) ? [arg] : fs.globSync(arg);
  if (!files.length) {
    console.error('No match:',arg);
    process.exitCode=2;
  }
  for (const file of files) {
    if(fs.statSync(file).isDirectory()) {
      for (const inner of fs.globSync('**/*.[gG][lL][bB]',{cwd:file})) inputs.add(path.resolve(file,inner));
    } else inputs.add(path.resolve(file));
  }
}
if (!inputs.size) {
  console.error('Usage: node validate.mjs <GLB file(s), directory or wildcard pattern(s)>');
  process.exit(2);
}

const totals={files:0,errors:0,warnings:0,infos:0,hints:0,truncated:0,failed:0};
const levels=['error','warning','info','hint'];
console.log('Khronos glTF Validator',validator.version());
for (const file of [...inputs].sort()) {
  totals.files++;
  try {
    const report = await validator.validateBytes(fs.readFileSync(file), {
      uri:path.basename(file), format:'glb', maxIssues:2000, writeTimestamp:false,
      externalResourceFunction:async()=>{throw new Error('External files unsupported. Expected a self-contained GLB.');}
    });
    const {numErrors,numWarnings,numInfos,numHints,messages,truncated}=report.issues;
    totals.errors+=numErrors;totals.warnings+=numWarnings;totals.infos+=numInfos;totals.hints+=numHints;
    if(truncated) totals.truncated++;
    if(numErrors||truncated) totals.failed++;
    console.log(path.relative(process.cwd(),file),JSON.stringify({
      errors:numErrors,warnings:numWarnings,infos:numInfos,hints:numHints,truncated,
      vertices:report.info?.totalVertexCount, triangles:report.info?.totalTriangleCount
    }));
    const grouped = new Map();
    for (const msg of messages) {
      if(!grouped.has(msg.code)) grouped.set(msg.code,{...msg,count:0});
      grouped.get(msg.code).count++;
    }
    for(const msg of grouped.values()) {
      console.log(' ',levels[msg.severity],msg.code,'x'+msg.count,msg.pointer??msg.offset??'',msg.message.slice(0,220));
    }
  } catch(err) {
    console.error('Validation failed:',file,String(err));totals.failed++;
  }
}
console.log('Total',JSON.stringify(totals));
if(totals.failed) process.exitCode=1;
