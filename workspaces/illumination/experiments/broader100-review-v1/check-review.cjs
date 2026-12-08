// Exercise the actual generated review script without browser/file access.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const source = fs.readFileSync(process.argv[2], 'utf8').match(/<script>([\s\S]*)<\/script>/)[1];
const elements = new Map();
function element(id = '') {
  return {id, value: '', checked: false, textContent: '', style: {}, children: [],
    append(v) {this.children.push(v);}, replaceChildren() {this.children = [];},
    setPointerCapture() {}, click() {this.clicked = true;}};
}
const context = vm.createContext({
  document: {getElementById(id) {if (!elements.has(id)) elements.set(id, element(id)); return elements.get(id);},
    createElement: () => element()},
  localStorage: {getItem: () => null, setItem() {}},
  Image: class {constructor() {this.complete = false; this.naturalWidth = 0;}},
  location: {hash: ''}, Blob, URL, setTimeout,
});
vm.runInContext(source, context);
const result = vm.runInContext(`(() => {
  const check=(ok,message)=>{if(!ok)throw Error(message);};
  check(frames.length===100,'wrong frame count');
  check(Object.keys(state).length===0,'builder created local reviews');
  for(index=0;index<frames.length;index++){
    const f=frames[index],r=value();
    check(r.annotation_status==='unreviewed'&&!r.human_attestation&&!r.complete_frame_checked&&!r.reviewer&&!r.review_date,'AI draft was approved');
    check(JSON.stringify(r.objects)===JSON.stringify(f.proposed_objects),'AI boxes not prefilled');
  }
  index=frames.findIndex(f=>f.proposed_ball_state==='visible');show();
  let rejected=false;try{gather(true);}catch(e){rejected=true;}
  check(rejected,'approved without reviewer/attestation');
  const original=clone(value());keepDraft();
  check(Object.keys(state).length===0,'untouched prefill became saved state');
  $('reviewer').value='Synthetic test reviewer';$('attest').checked=true;
  let reviewed=gather(true);
  check(reviewed.annotation_status==='human_reviewed'&&reviewed.human_attestation,'explicit review failed');
  check(reviewed.complete_frame_checked===false,'all-ball scope auto-approved');
  $('ball-state').value='absent';$('objects').value='[]';rejected=false;
  try{gather(true);}catch(e){rejected=true;}
  check(rejected,'absence accepted without full-frame check');
  $('complete').checked=true;
  check(gather(true).ball_state==='absent','explicit full-frame absence failed');
  $('ball-state').value='ambiguous';
  reviewed=gather(true);
  check(reviewed.objects===null&&reviewed.annotation_status==='human_reviewed_excluded','ambiguity became negative');
  index=frames.findIndex(f=>f.proposed_ball_state==='ambiguous');show();
  check(!$('complete').checked&&!$('attest').checked,'review state leaked to next frame');
  return {frames:frames.length,checks:'prefill, untouched drafts, attestation, scope, absence and ambiguity passed'};
})()`, context);
assert.equal(result.frames, 100);
console.log(JSON.stringify(result));
