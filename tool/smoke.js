const fs=require('fs');const h=fs.readFileSync(process.argv[2],'utf8');const js=h.split('<script>')[1].split('</script>')[0];
const els={};
function El(id){return {id,innerHTML:'',textContent:'',value:'',style:{},dataset:{},hidden:false,clientWidth:+process.argv[3]||640,clientHeight:400,
 querySelector(){return El('q')},querySelectorAll(){return []},appendChild(){},setAttribute(){},getAttribute(){return '0'},getBoundingClientRect(){return{left:0,top:0}},scrollIntoView(){}}}
global.document={getElementById:id=>els[id]||(els[id]=El(id)),querySelector:s=>els[s]||(els[s]=El(s)),querySelectorAll:()=>[],createElement:()=>El('x'),documentElement:{}};
global.getComputedStyle=()=>({getPropertyValue:n=>'#123456'});
global.location={hash:process.argv[4]||''};global.history={replaceState(){}};global.addEventListener=()=>{};
global.ResizeObserver=class{observe(){}};global.MutationObserver=class{observe(){}};global.matchMedia=()=>({addEventListener(){}});
eval(js);
const bad=Object.entries(els).filter(([k,e])=>/NaN|undefined|Infinity/.test(e.innerHTML+e.textContent));
console.log('elements',Object.keys(els).length,'bad',bad.map(b=>b[0]));
console.log('H1:',els.headline.textContent);console.log('SUB:',els.sub.textContent);
console.log('FIGS:',els.figs.innerHTML.replace(/<[^>]+>/g,' | ').replace(/( \| )+/g,' | '));
console.log('CT:',els.ct.textContent,'svg len',els.lines.innerHTML.length, els.scatter.innerHTML.length);
console.log('MH:',els.mh.textContent,'| STATS:',els.mstats.innerHTML.replace(/<[^>]+>/g,' | ').replace(/( \| )+/g,' | '));
console.log('SQUAD:',els.squad.innerHTML.replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').slice(0,300));
