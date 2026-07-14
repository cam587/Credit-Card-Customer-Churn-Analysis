import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const OUT = process.env.DECK_OUT;
const QA = process.env.DECK_QA;
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const C = { ink: "#17202A", navy: "#16324F", blue: "#2F80ED", sky: "#D9F0FA", orange: "#F2994A", red: "#C0392B", gray: "#F2F4F7", mid: "#637083", white: "#FFFFFF", rule: "#D7DCE2" };

function shape(slide, name, left, top, width, height, fill=C.gray, line="none", radius="rounded-xl") {
  return slide.shapes.add({ geometry: "roundRect", name, position: { left, top, width, height }, fill,
    line: { style: "solid", fill: line, width: line === "none" ? 0 : 1 }, borderRadius: radius });
}
function text(slide, name, value, left, top, width, height, size=20, color=C.ink, bold=false, align="left") {
  const box=slide.shapes.add({ geometry:"textbox", name, position:{left,top,width,height}, fill:"none", line:{style:"solid",fill:"none",width:0} });
  box.text=value; box.text.style={fontSize:size,color,bold,alignment:align,fontFamily:"Arial"}; return box;
}
function base(title, kicker="CUSTOMER ATTRITION") {
  const s=deck.slides.add(); s.background.fill=C.white;
  text(s,"kicker",kicker,48,28,500,26,13,C.blue,true);
  text(s,"slide-title",title,48,65,1160,62,36,C.ink,true);
  s.shapes.add({geometry:"rect",name:"accent-rule",position:{left:48,top:132,width:1184,height:3},fill:C.blue,line:{style:"solid",fill:C.blue,width:0}});
  return s;
}
function footer(s,n,source="Source: BankChurners.csv; static cross-sectional snapshot") {
  text(s,"source",source,48,684,980,18,11,C.mid,false);
  text(s,"page",String(n),1180,684,50,18,11,C.mid,true,"right");
}
function metric(s,name,value,label,left,top,width=260,accent=C.blue) {
  shape(s,name,left,top,width,150,C.gray,"none");
  text(s,name+"-value",value,left+20,top+22,width-40,55,38,accent,true);
  text(s,name+"-label",label,left+20,top+84,width-40,50,17,C.ink,false);
}

// 1. Title
{
  const s=deck.slides.add(); s.background.fill=C.white;
  text(s,"eyebrow","PORTFOLIO CASE STUDY",52,45,420,28,14,C.blue,true);
  text(s,"title","Credit Card Customer\nAttrition & Retention Strategy",52,145,820,170,52,C.ink,true);
  text(s,"subtitle","Python · SQL · Power BI · Machine Learning",56,345,720,38,23,C.mid,false);
  shape(s,"thesis",790,118,420,390,C.navy,"none","rounded-2xl");
  text(s,"thesis-value","16.1%",835,175,330,90,64,C.white,true,"center");
  text(s,"thesis-label","observed attrition rate",835,270,330,40,21,C.white,false,"center");
  text(s,"thesis-copy","Retention opportunity is concentrated in customers showing lower transaction activity and greater inactivity.",835,342,330,115,20,C.white,false,"center");
  text(s,"author","Colin · July 2026",52,625,500,28,16,C.mid,false);
}

// 2. Executive answer
{
  const s=base("The portfolio has a measurable, concentrated retention opportunity");
  metric(s,"customers","10,127","unique customer records",48,175,260,C.navy);
  metric(s,"attrited","1,627","observed attritions",340,175,260,C.red);
  metric(s,"rate","16.1%","portfolio attrition rate",632,175,260,C.orange);
  metric(s,"capture","94.7%","attritions captured in highest-risk 20%",924,175,308,C.blue);
  shape(s,"answer",48,365,1184,250,C.sky,"none","rounded-2xl");
  text(s,"answer-head","Executive answer",78,394,260,34,20,C.navy,true);
  text(s,"answer-copy","Prioritize behavior-triggered retention. Attrited customers completed 34.6% fewer transactions and generated 33.5% lower transaction value than existing customers. Use personalized save outreach for high-risk/high-value customers and lower-cost digital reactivation for inactive/low-activity customers.",78,445,1090,115,25,C.ink,true);
  text(s,"answer-caveat","Recommendations require controlled experiments; the public Kaggle snapshot does not establish causal offer effectiveness.",78,575,1090,28,16,C.mid,false);
  footer(s,2);
}

// 3. Engagement evidence
{
  const s=base("Attrited customers show materially weaker transaction engagement","");
  shape(s,"chart-frame",48,175,720,450,C.gray,"none","rounded-2xl");
  text(s,"bar-label1","Transaction count gap",95,245,220,30,17,C.ink,true);
  shape(s,"bar-bg1",95,290,570,42,C.white,C.rule,"rounded-xl");
  shape(s,"bar-fill1",95,290,493,42,C.orange,"none","rounded-xl");
  text(s,"bar-value1","34.6%",600,294,70,30,17,C.ink,true,"right");
  text(s,"bar-label2","Transaction value gap",95,380,220,30,17,C.ink,true);
  shape(s,"bar-bg2",95,425,570,42,C.white,C.rule,"rounded-xl");
  shape(s,"bar-fill2",95,425,477,42,C.blue,"none","rounded-xl");
  text(s,"bar-value2","33.5%",600,429,70,30,17,C.ink,true,"right");
  text(s,"scale","0%",95,500,50,24,13,C.mid,false); text(s,"scale-max","40%",620,500,50,24,13,C.mid,false,"right");
  shape(s,"gap1",810,190,370,170,C.navy,"none","rounded-2xl");
  text(s,"gap1-val","34.6%",845,220,300,60,44,C.white,true);
  text(s,"gap1-label","fewer transactions",845,285,300,36,19,C.white,false);
  shape(s,"gap2",810,390,370,170,C.blue,"none","rounded-2xl");
  text(s,"gap2-val","33.5%",845,420,300,60,44,C.white,true);
  text(s,"gap2-label","lower transaction value",845,485,300,36,19,C.white,false);
  text(s,"note","Percent lower for attrited customers vs. existing customers.",90,575,650,25,14,C.mid,false);
  footer(s,3);
}

// 4. Risk concentration
{
  const s=base("Cross-validated risk tiers sharply concentrate observed attrition","");
  shape(s,"chart-frame",48,175,760,450,C.gray,"none","rounded-2xl");
  s.charts.add("bar",{name:"risk-tier-chart",position:{left:85,top:220,width:680,height:330},
    categories:["Low","Medium","High","Critical"],
    series:[{name:"Observed attrition rate",values:[0,2.8,57.3,94.9],fill:C.blue}],hasLegend:false,
    dataLabels:{showValue:true,position:"outEnd"},yAxis:{minimumScale:0,maximumScale:100,majorGridlines:{style:"solid",fill:C.rule,width:1}}});
  metric(s,"top20","2,026","customers in highest-risk 20%",850,190,330,C.navy);
  metric(s,"lift","4.7x","attrition concentration vs. portfolio",850,380,330,C.orange);
  text(s,"model-note","Champion: Random Forest · holdout ROC-AUC 0.984 · out-of-fold ROC-AUC 0.986",850,560,330,55,16,C.mid,false);
  footer(s,4,"Source: Cross-validated classification scores; not an out-of-time production forecast");
}

// 5. Priority audiences
{
  const s=base("Two audiences should anchor the initial retention test");
  shape(s,"aud1",48,185,560,390,C.navy,"none","rounded-2xl");
  text(s,"aud1-title","Priority save",82,220,470,40,27,C.white,true);
  text(s,"aud1-val","279",82,285,470,80,60,C.white,true);
  text(s,"aud1-label","high-risk / high-value customers",82,365,470,36,20,C.white,false);
  text(s,"aud1-action","Action: personalized outreach and a tailored save offer. Use high-touch treatment only where value can justify the cost.",82,430,470,100,20,C.white,false);
  shape(s,"aud2",672,185,560,390,C.sky,"none","rounded-2xl");
  text(s,"aud2-title","Digital reactivation",706,220,470,40,27,C.navy,true);
  text(s,"aud2-val","1,011",706,285,470,80,60,C.blue,true);
  text(s,"aud2-label","inactive / low-activity customers",706,365,470,36,20,C.ink,false);
  text(s,"aud2-action","Action: low-cost digital reminders plus a limited-time engagement reward. Escalate only after demonstrated response.",706,430,470,100,20,C.ink,false);
  text(s,"rule","Segment definitions are derived from out-of-fold risk, value percentile, inactivity, and transaction behavior.",48,610,1184,30,16,C.mid,false,"center");
  footer(s,5);
}

// 6. Retention playbook
{
  const s=base("Match intervention cost to customer risk, value, and behavior");
  const items=[
    ["HIGH RISK + HIGH VALUE","Personalized save offer","Priority outreach; protect relationship value",C.navy],
    ["INACTIVE + LOW ACTIVITY","Digital reactivation","Reminder plus limited-time reward",C.blue],
    ["DECLINING ACTIVITY","Engagement recovery","Category-specific spend incentive",C.orange],
    ["LOWER RISK","Maintain","Avoid costly incentives; preserve control pool",C.mid]
  ];
  items.forEach((d,i)=>{const y=175+i*112;shape(s,"row"+i,48,y,1184,88,i%2?C.gray:C.white,C.rule,"rounded-xl");
    text(s,"seg"+i,d[0],72,y+19,290,42,17,d[3],true);text(s,"act"+i,d[1],390,y+19,300,42,21,C.ink,true);text(s,"why"+i,d[2],710,y+19,470,50,18,C.mid,false);});
  text(s,"strategy-note","Do not operationalize demographic targeting without compliance and fair-lending review.",48,635,1184,28,16,C.red,true,"center");
  footer(s,6);
}

// 7. Experiment and measurement
{
  const s=base("Prove incremental retention before scaling the program");
  const steps=[
    ["01","Define","Lock eligible audience, treatment, and contact guardrails"],
    ["02","Randomize","Assign treatment and holdout within each priority segment"],
    ["03","Measure","Track retention, reactivation, spend, cost, complaints, opt-outs"],
    ["04","Scale","Expand only where incremental value exceeds treatment cost"]
  ];
  steps.forEach((d,i)=>{const x=48+i*296;shape(s,"step"+i,x,195,260,260,i===0?C.sky:C.gray,"none","rounded-2xl");
    text(s,"num"+i,d[0],x+24,220,70,38,22,C.blue,true);text(s,"st"+i,d[1],x+24,275,210,38,25,C.ink,true);text(s,"sd"+i,d[2],x+24,330,210,90,18,C.mid,false);});
  shape(s,"guard",48,500,1184,115,C.navy,"none","rounded-xl");
  text(s,"guard-head","Guardrails",75,525,170,30,19,C.white,true);
  text(s,"guard-copy","Customer contact preferences · complaint and opt-out rates · fairness review · cost per retained customer · model drift and calibration",255,522,920,62,19,C.white,false);
  footer(s,7);
}

// 8. Close
{
  const s=deck.slides.add(); s.background.fill=C.navy;
  text(s,"close-kicker","RECOMMENDATION",52,48,300,28,14,C.sky,true);
  text(s,"close-title","Start narrow, test rigorously,\nand scale only proven value.",52,150,930,150,48,C.white,true);
  text(s,"close-copy","Use the 279 high-risk/high-value and 1,011 inactive/low-activity audiences as the first retention test. Rebuild with temporal data before production scoring.",56,345,900,90,24,C.white,false);
  text(s,"close-metrics","16.1% baseline  ·  94.7% capture  ·  4.7x lift",56,505,900,48,26,C.sky,true);
  text(s,"close-foot","Public Kaggle portfolio case study · Python · SQLite · Power BI",56,650,900,24,15,C.white,false);
}

await fs.mkdir(QA,{recursive:true});
for (const [i,s] of deck.slides.items.entries()) {
  const stem=`slide-${String(i+1).padStart(2,"0")}`;
  const png=await deck.export({slide:s,format:"png",scale:1});
  await fs.writeFile(`${QA}/${stem}.png`,new Uint8Array(await png.arrayBuffer()));
  const layout=await s.export({format:"layout"}); await fs.writeFile(`${QA}/${stem}.layout.json`,await layout.text());
}
const montage=await deck.export({format:"webp",montage:true,scale:1});
await fs.writeFile(`${QA}/deck-montage.webp`,new Uint8Array(await montage.arrayBuffer()));
const pptx=await PresentationFile.exportPptx(deck); await pptx.save(OUT);
const inspection=await deck.inspect({kind:"slide,textbox,shape,image,chart,table",maxChars:20000});
await fs.writeFile(`${QA}/inspection.ndjson`,inspection.ndjson);
console.log(OUT);
