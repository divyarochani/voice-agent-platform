export interface ParsedGoal {
  price: string | null; discount: string | null;
  firstN: string | null; bizContext: string;
  isShoe: boolean; isFood: boolean; isEdu: boolean; isRE: boolean;
}
export function parseGoal(goal: string, bizType: string): ParsedGoal {
  const g = goal.toLowerCase(); const bt = bizType.toLowerCase();
  const priceM   = goal.match(/₹?\s*(\d[\d,]*)/);
  const discM    = goal.match(/(\d+)\s*%\s*(?:off|discount)/i);
  const firstNM  = goal.match(/(?:first|pehle)\s*(\d+)\s*customer/i);
  return {
    price:      priceM  ? '₹' + priceM[1].replace(',','')  : null,
    discount:   discM   ? discM[1] + '% off'               : null,
    firstN:     firstNM ? firstNM[1]                        : null,
    bizContext: bizType,
    isShoe: g.includes('footwear')||g.includes('shoe')||g.includes('joota')||bt.includes('footwear'),
    isFood: g.includes('food')||g.includes('catering')||g.includes('thali')||bt.includes('catering'),
    isEdu:  g.includes('course')||g.includes('batch')||g.includes('coaching')||bt.includes('education'),
    isRE:   g.includes('property')||g.includes('flat')||g.includes('plot')||bt.includes('real estate'),
  };
}
export function buildScript(bizName: string, campName: string, parsed: ParsedGoal, lang: string, tone: string): string {
  const { price, discount, firstN, isShoe, isFood, isEdu, isRE } = parsed;
  const disc = discount || 'special discount';
  let ctx = isShoe ? `Humari ${bizName} shop pe ${campName} chal raha hai — naya footwear collection aaya hai!`
          : isFood ? `${bizName} ki taraf se ${campName} ke liye aapko personally invite karna tha.`
          : isEdu  ? `Humara ${campName} batch shuru hone wala hai — ${bizName} mein limited seats hain.`
          : isRE   ? `${bizName} mein ${campName} property available hai — location aur price dono perfect.`
                   : `${bizName} ki taraf se ${campName} ke baare mein kuch khaas batana tha.`;
  let offer = price && firstN ? `Pehle ${firstN} customers ko ${disc} milega, uske baad bhi sirf ${price}.`
            : price           ? `Sirf ${price} mein — aur abhi ${disc} bhi chal raha hai.`
            : firstN          ? `Pehle ${firstN} customers ko ${disc} — spots bahut kam hain!`
                              : `${disc} chal raha hai — limited time ke liye.`;
  let obj = isShoe ? `Bilkul! Lekin premium quality ke saath yeh price market mein best hai.`
          : isFood ? `Samajh sakta hun! Lekin quality aur quantity dono mein hum best hain.`
                   : `Bilkul! Lekin yeh offer limited time ke liye hai. Aaj best deal milegi.`;
  return `// Greeting\nNamaste! Main ${bizName} se bol raha hun.\nKya main {customer_name} ji se baat kar sakta hun?\n\n// Context (${lang} · ${tone})\n${ctx}\n\n// Offer\n${offer}\n\n// Interest Check\nKya aap interested hain? Aapke liye slot reserve kar sakta hun.\n\n// Objection Handler\n${obj}\n\n// Closing\nToh kya main aapka booking confirm kar lun?\nSirf 2 minute — aaj best deal milegi!`;
}
