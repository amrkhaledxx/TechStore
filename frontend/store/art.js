"use strict";
// Local artwork for the sample catalog. All geometry and colours live here.
(() => {
  const grad = (id,colors,axis="") => `<linearGradient id="${id}" ${axis}>${colors.split(' ').map((c,i,a)=>`<stop offset="${i/(a.length-1)}" stop-color="#${c}"/>`).join('')}</linearGradient>`;
  const down='x2="0" y2="1"', diag='x2=".8" y2="1"';
  const gradients = grad("metal","232837 c4cce3 9099b5 333b50 171b25 686f89",diag)
    +grad("rim","11121d 535b77 242738 111221 40465c 0f1222")
    +grad("rubber","0b0d18 33394b 191c2c 0c0e18 2d344a",diag)
    +grad("art-panel","52596f 2c3347 141725 080b14",diag)
    +grad("key","414a62 23293d 141d34",down)
    +grad("shell","858fa9 464e65 202638 121723 363c50",diag)
    +grad("neon","baf875 6de8da 7c94ff b675fa f076cb")
    +grad("cream","ffffff f1f2f9 cbd0e3 8b94b5",diag)
    +grad("glass","060d28 2a2880 8787ff 222896 090f33",diag)
    +grad("wave","8ed6fe b4a1ff 8261eb 4514ac 10186d",diag);
  const logo='<path d="M3 5h27l-3 6H16l-3 15H6l3-15H1zM20 14h6l-2 6h-6z"/>';
  const headphones=`
  <g transform="translate(178 114) rotate(-19) scale(.91)">
    <g fill="none" stroke-linecap="round">
      <path d="M-89 21C-99-68-61-105 0-105S96-71 87 27" stroke="#090c18" stroke-width="27"/>
      <path d="M-87 19C-95-61-52-94 0-94S93-64 84 24" stroke="url(#rubber)" stroke-width="16"/>
      <path d="M-91 15C-100-66-61-109-1-109S100-67 89 19" stroke="url(#shell)" stroke-width="17"/>
      <path d="M-98 -1C-100-74-58-116-1-116S99-70 97-2" stroke="url(#metal)" stroke-width="2.5"/>
      <path d="M-91 25L-92 -7M89 25L92 -7" stroke="url(#metal)" stroke-width="15"/>
      <path d="M-92 7l-1-13M90 7l1-13" stroke="#cff884" stroke-width="15"/>
    </g>
    <g transform="translate(75 46) rotate(12)">
      <rect x="-24" y="-49" width="51" height="109" rx="24" fill="url(#rim)"/>
      <ellipse rx="35" ry="56" fill="url(#rubber)"/>
      <ellipse cx="-12" rx="36" ry="56" fill="#0b0e19" stroke="#373b52"/>
      <ellipse cx="-21" rx="32" ry="56" fill="url(#rubber)" stroke="#454e63"/>
      <ellipse cx="-23" rx="18" ry="39" fill="#070915" stroke="#202639" stroke-width="2"/>
      <ellipse cx="-28" rx="11" ry="34" fill="#141928"/>
    </g>
    <g transform="translate(-69 47) rotate(-12)">
      <rect x="-20" y="-55" width="72" height="113" rx="33" fill="url(#rubber)" stroke="#3c4459"/>
      <ellipse cx="27" rx="36" ry="57" fill="url(#rubber)"/>
      <ellipse cx="10" rx="38" ry="58" fill="url(#rim)" stroke="#111627" stroke-width="3"/>
      <ellipse cx="2" rx="41" ry="58" fill="url(#shell)" stroke="#080a14"/>
      <ellipse cx="-6" rx="40" ry="53" fill="url(#art-panel)" stroke="#78819c" stroke-width="1.2"/>
      <ellipse cx="-7" rx="33" ry="46" fill="url(#rubber)" stroke="#0a0b15" stroke-width="3"/>
      <ellipse cx="-7" rx="32" ry="45" fill="url(#art-panel)" stroke="#beee86" stroke-width="2.1"/>
      <g transform="translate(-20 -15) scale(.8 1)" fill="#cdfa74">${logo}</g>
      <path d="M-17-53h29l6 5h-40z" fill="#171b27"/>
      <path d="M-30 37q-24 8-35 2" stroke="#0c1122" fill="none" stroke-width="5"/>
      <rect x="-75" y="31" width="26" height="13" rx="5" fill="url(#key)" stroke="#202537"/>
      <path d="M-71 35v5" stroke="#cef879" stroke-width="2"/>
    </g>
  </g>`;
  const mouse=`<g transform="translate(182 120) rotate(31) scale(1.09)">
    <path d="M-49-71Q9-102 49-67Q59-48 56-8C57 25 83 76 23 96Q-22 109-52 78Q-71 57-56 4Q-48-12-55-35Z" fill="url(#rim)" stroke="#111629" stroke-width="3"/>
    <path d="M-52-40Q-44-8-58 28Q-71 87 1 90Q66 88 58 29L52-24" stroke="url(#neon)" fill="none" stroke-width="3"/>
    <path d="M-51-67Q0-97 45-69C56-4 36-20 52 26C83 107-90 107-50 11Q-42-7-51-67Z" fill="url(#art-panel)"/>
    <path d="M-47-17L-4 6H5L46-17M0-82V5" stroke="#090d16" fill="none" stroke-width="3"/>
    <path d="M-50-69Q-33-82-4-82L-6 2L-46-20Z" fill="url(#shell)"/>
    <path d="M5-82Q39-80 46-68L46-21L6 1Z" fill="url(#art-panel)"/>
    <rect x="-10" y="-69" width="20" height="51" rx="10" fill="#0d101b"/>
    <rect x="-6" y="-65" width="12" height="32" rx="5" fill="url(#rim)" stroke="#87fce0" stroke-width="1.6"/>
    <path d="M-4-60h8m-8 5h8m-8 5h8m-8 5h8m-8 5h8" stroke="#090d16" stroke-width="2"/>
    <path d="M-4-13h8" stroke="#a3b7ff" stroke-width="3"/>
    <g transform="translate(-14 36) scale(.9)" fill="#a2b4ff">${logo}</g></g>`;
  const keys=[[1,1,1,1,1,1,1,1,1,1,1,1,2],[1.5,1,1,1,1,1,1,1,1,1,1,1,1.5],[1.8,1,1,1,1,1,1,1,1,1,1,2.2],[2.2,1,1,1,1,1,1,1,1,1,2.8],[1.3,1.2,1.2,4.6,1.3,1.4,1,1,1]];
  const keyboard=`<g transform="matrix(.98 -.23 .39 .84 25 108)">
    <rect width="269" height="120" rx="9" fill="url(#rim)"/>
    <rect width="269" height="109" rx="8" fill="#101523" stroke="#6c7392" stroke-width="2"/>
    <rect x="5" y="6" width="259" height="96" rx="4" fill="url(#neon)"/>
    ${keys.map((row,r)=>{let x=6;return row.map((k,i)=>{
      const w=k*18.4-1.7;
      const val=`<g transform="translate(${x} ${7+r*19})"><rect width="${w}" height="18" rx="2.4" fill="#161d35"/>
        <rect x=".4" y="-2" width="${w-1}" height="16" rx="2.5" fill="${(!r&&!i)||(r===2&&k>2)?'#c8f975':(r===0||i===0||i===row.length-1?'#7984aa':'url(#key)')}" stroke="#46516e"/>
        ${k<2?'<path d="M4 3h4v1H5v2" stroke="#e3eaff" fill="none" stroke-width=".85"/>':''}</g>`;x+=k*18.4;return val}).join("")}).join("")}
    <path d="M7 114H262" stroke="url(#neon)" stroke-width="2"/></g>`;
  function screen(portable){
    return `<g transform="${portable?'matrix(.88 -.105 .11 .92 45 45)':'translate(35 21)'}">
    ${portable?'':'<path d="M125 151L120 194L75 205L72 211H217L213 205L170 194L164 151Z" fill="url(#rim)"/><path d="M74 206H216" stroke="#848da7" stroke-width="2"/>'}
    <rect width="290" height="168" rx="8" fill="url(#rim)" stroke="#55607b" stroke-width="2"/>
    <rect x="6" y="6" width="278" height="150" rx="3" fill="url(#glass)"/>
    <path d="M6 146C42 126 66 18 155 52S236 44 284 15V156H6Z" fill="url(#wave)"/>
    <path d="M6 152C115 146 99 68 201 88S260 117 284 116V156H6Z" fill="url(#glass)"/>
    <path d="M6 151C140 87 115 29 220 62Q260 66 284 15" stroke="#c6e8ff" fill="none" stroke-width="1.6"/>
    <path d="M133 162H157" stroke="#abb2d2" stroke-width="1.4"/>
    ${portable?`<g transform="matrix(1 0 -.68 .34 0 168)">
      <rect width="290" height="131" rx="7" fill="#191e32"/>
      <rect width="290" height="115" rx="8" fill="url(#metal)"/>
      <rect x="16" y="7" width="259" height="70" rx="4" fill="#0e1526"/>
      ${Array.from({length:5},(_,i)=>`<path d="M20 ${15+i*13}H270" stroke="#3d4863" stroke-width="10" stroke-dasharray="15 3"/>`).join('')}
      <rect x="104" y="81" width="78" height="30" rx="3" fill="#484e61" stroke="#acb8cd"/>
    </g>`:''}</g>`;
  }
  const controller=`<g transform="translate(179 127) rotate(-12) scale(1.07)">
    <path d="M-74-75Q0-54 78-75L110-16L80 29L47 39L25 23H-26L-53 38L-97 11L-112-19Z" fill="url(#art-panel)" stroke="#0b1020" stroke-width="4"/>
    ${[-1,1].map(s=>`<g transform="scale(${s} 1)">
      <path d="M21-61L84-78C111-75 138 73 112 84Q96 96 72 53L51 24L23-14Z" fill="url(#metal)"/>
      <path d="M21-64L83-79C111-76 137 68 112 81C90 80 89 26 57 12L36-11Z" fill="url(#cream)"/>
      <path d="M25-61Q52-40 49 0" stroke="#6a7ff9" stroke-width="3" fill="none"/>
      <circle cx="37" cy="12" r="22" fill="#0b1122"/>
      <circle cx="37" cy="9" r="16" fill="url(#shell)" stroke="#525c75" stroke-width="1.5"/>
      <circle cx="37" cy="9" r="12" fill="#191e30"/>
    </g>`).join("")}
    <path d="M-35-62H35L22-22H-22Z" fill="url(#cream)"/>
    <path d="M-82-28H-51M-66-44V-13" stroke="#252c44" stroke-width="11"/>
    ${['#6f61fb','#fe7953','#44bd98','#ee629a'].map((color,i)=>`<g transform="translate(69 -28) rotate(${90*i})"><circle cy="-16" r="8" fill="#273048"/><circle cy="-16" r="4" stroke="${color}" stroke-width="2" fill="none"/></g>`).join("")}
  </g>`;
  const phone=`<g transform="translate(177 126) rotate(15)"><rect x="-51" y="-106" width="102" height="212" rx="17" fill="#111523" stroke="url(#metal)" stroke-width="5"/><rect x="-46" y="-100" width="92" height="200" rx="13" fill="url(#wave)"/><rect x="-18" y="-97" width="36" height="8" rx="4" fill="#121529"/></g>`;
  const parts={headphones,controller,keyboard,mouse,phone,monitor:screen(false),laptop:screen(true),
    box:`<g transform="translate(179 127)"><path d="M0-94L90-49V45L0 94L-90 45V-49Z" fill="url(#art-panel)"/><path d="M0-94L90-49L0 0L-90-49Z" fill="url(#shell)"/><path d="M0 0V94L90 45V-49Z" fill="#151c30"/><path d="M-53-68L41-23V2L60-9V-33L-32-78Z" fill="#c9f780"/></g>`};
  document.getElementById("graphics").innerHTML=`<defs>${gradients}</defs>`+Object.entries(parts)
    .map(([key,art])=>`<symbol id="art-${key}" viewBox="0 0 360 252">${art}</symbol>`).join("");
})();
