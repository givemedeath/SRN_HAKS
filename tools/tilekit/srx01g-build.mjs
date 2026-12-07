// SRX01G uses the pinned flat SRX01 tiles and appends slope variants as needed by an export.
export const id='srx01g';
export const baseCommit='9248e2dff797aea590efe21218c358bc97b8fd32';
export const stepM=1;

function rotate(axis,angle,p){
 const n=Math.hypot(...axis);
 if(!n||!angle)return p;
 const [a,b,c]=axis.map(x=>x/n),[x,y,z]=p,s=Math.sin(angle),co=Math.cos(angle),d=(a*x+b*y+c*z)*(1-co);
 return [x*co+(b*z-c*y)*s+a*d,y*co+(c*x-a*z)*s+b*d,z*co+(a*y-b*x)*s+c*d];
}

function deformation(mask,x,y){
 const [a,b,c,d]=[0,1,2,3].map(i=>(mask>>i)&1);
 const u=Math.max(0,Math.min(1,(x+5)/10)),v=Math.max(0,Math.min(1,(y+5)/10));
 return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v;
}

/** Keep geometry, material references, and planar boundary profiles of a known flat donor. */
export function slopeModel(ascii,from,model,mask){
 if(!Number.isInteger(mask)||mask<1||mask>14||ascii.includes('\0'))throw Error('A slope needs an ASCII flat donor and a one-step corner mask.');
 const lines=ascii.split(/\r?\n/),nodes=new Map();
 let node=null,geometry=false;
 for(let i=0;i<lines.length;i++){
  const [key,a,b]=lines[i].trim().toLowerCase().split(/\s+/);
  if(key==='beginmodelgeom')geometry=true;
  if(key==='endmodelgeom')geometry=false;
  if(!geometry)continue;
  if(key==='node'){node={type:a,name:b,start:i,position:[0,0,0],axis:[0,0,1],angle:0};nodes.set(b,node);}
  if(key==='endnode'&&node){node.end=i;node=null;}
  if(!node)continue;
  const values=lines[i].trim().split(/\s+/).slice(1).map(Number);
  if(key==='position')node.position=values.slice(0,3);
  if(key==='orientation'){node.axis=values.slice(0,3);node.angle=values[3];}
  if(key==='parent')node.parent=a;
  if(key==='verts'){node.verts=i+1;node.count=Number(a);}
 }
 for(const n of nodes.values()){
  if(!n.count)continue;
  const chain=[n];
  while(nodes.has(chain.at(-1).parent)){
   const p=nodes.get(chain.at(-1).parent);
   if(chain.includes(p))throw Error('Cyclic donor model.');
   chain.push(p);
  }
  const own=[...chain].reverse();
  for(let i=n.verts;i<n.verts+n.count;i++){
   const [x,y,z,...rest]=lines[i].trim().split(/\s+/).map(Number);
   let p=[x,y,z];
   for(const t of chain)p=rotate(t.axis,t.angle,p).map((v,j)=>v+t.position[j]);
   p[2]+=deformation(mask,p[0],p[1]);
   for(const t of own)p=rotate(t.axis,-t.angle,p.map((v,j)=>v-t.position[j]));
   if(p.some(v=>!Number.isFinite(v)))throw Error('Invalid donor model vertex.');
   lines[i]='    '+p.map(v=>v.toFixed(6)).concat(rest).join(' ');
  }
  if(n.type==='aabb'){
   const start=lines.findIndex((line,i)=>i>n.start&&i<n.end&&/^\s*aabb\s/i.test(line));
   if(start>=0){
    // Expand the donor's acceleration bounds conservatively. Triangle intersections still use the fitted mesh.
    for(let i=start;i<n.end;i++){
     const words=lines[i].trim().split(/\s+/),prefix=i===start?words.shift()+' ':'';
     if(words.length!==7||words.some(v=>!Number.isFinite(Number(v))))break;
     for(let axis=0;axis<3;axis++){words[axis]=Number(words[axis])-1;words[axis+3]=Number(words[axis+3])+1;}
     lines[i]='    '+prefix+words.join(' ');
    }
   }
  }
 }
 const walk=[...nodes.values()].filter(n=>n.type==='aabb'&&n.count);
 if(walk.length!==1)throw Error(`${from} does not have exactly one embedded walkmesh.`);
 const n=walk[0];
 if((n.parent!==from&&n.parent!=='null')||n.angle||nodes.get(n.parent)?.angle||nodes.get(n.parent)?.position.some(Boolean))throw Error(`${from} has a nested walkmesh.`);
 const rename=text=>text.replace(new RegExp(`\\b${from}\\b`,'gi'),model);
 const mdl=rename(lines.join('\n'));
 const wok=rename(['newmodel '+from,'setsupermodel '+from+' null','classification TILE','setanimationscale 1','beginmodelgeom '+from,
  'node dummy '+from,'  parent NULL','endnode',...lines.slice(n.start,n.end+1),'endmodelgeom '+from,'donemodel '+from,''].join('\n'));
 return {mdl,wok};
}

export function companionSet(source,variants){
 const text=source.replace(/\r\n/g,'\n');
 const tiles=/^\[TILES\]\s*\nCount=(\d+)/im.exec(text),parts=new Map([...text.matchAll(/^\[TILE(\d+)\]\n([^[]*)/gm)].map(m=>[Number(m[1]),m[2]]));
 if(!tiles||parts.size!==Number(tiles[1]))throw Error('Incomplete SRX01 set.');
 const count=Number(tiles[1]);
 const next=text.replace(/^Name=SRX01$/im,'Name=SRX01G').replace(/^Transition=15$/im,'Transition=1')
  .replace(/^UnlocalizedName=.*$/im,'UnlocalizedName=SRN City Exterior (Graded)')
  .replace(/^((?:TopLeft|TopRight|BottomLeft|BottomRight)Height=)(-?\d+)$/gm,(_,key,height)=>key+Number(height)*15)
  .replace(tiles[0],tiles[0].replace(/\d+$/,count+variants.length));
 const appended=[];
 for(const [i,{tileIndex,mask,model}] of variants.entries()){
  const block=parts.get(tileIndex);
  if(!block||!/^Doors=0\s*$/m.test(block))throw Error('Slope variants require a ground tile without door hooks.');
  const heights={BottomLeft:mask&1,BottomRight:(mask>>1)&1,TopLeft:(mask>>2)&1,TopRight:(mask>>3)&1};
  appended.push(`[TILE${count+i}]\n`+block.trim().replace(/^Model=.*$/m,'Model='+model)
   .replace(/^((?:TopLeft|TopRight|BottomLeft|BottomRight)Height)=-?\d+$/gm,(_,key)=>key+'='+heights[key.slice(0,-6)]));
 }
 if(!/^\[GROUPS\]$/m.test(next))throw Error('Missing SRX01 group table.');
 // The NWN:EE Windows SET parser rejects this table when delivered with bare LF.
 return next.replace(/^\[GROUPS\]$/m,()=>appended.length?appended.join('\n\n')+'\n\n[GROUPS]':'[GROUPS]').replaceAll('\n','\r\n');
}
