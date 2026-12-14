import './DoorstepScene.css';

function Tree({ x, y, scale }) {
  return <g transform={`translate(${x} ${y}) scale(${scale})`}>
    <ellipse rx="35" ry="10" fill="#35668c" opacity=".14" />
    <path d="M0 0V-92M0-48L-22-76M0-34L21-66" stroke="#976546" strokeWidth="8" strokeLinecap="round" />
    <g className="visit-leaves" fill="url(#visitLeaf)">
      <ellipse cy="-107" rx="37" ry="61" />
      <ellipse cx="-23" cy="-85" rx="27" ry="38" />
      <ellipse cx="24" cy="-80" rx="24" ry="34" />
    </g>
  </g>;
}

function ServiceVan() {
  return <g className="visit-van">
    <ellipse cx="182" cy="300" rx="125" ry="24" fill="#426790" opacity=".28" filter="url(#visitBlur)" />
    <path fill="#263950" d="M63 275L192 318L299 278L150 246Z" />
    <path fill="url(#visitSide)" d="M144 220L181 186Q186 182 194 184L294 211Q303 214 303 222V276Q303 281 297 283L180 323L175 262Z" />
    <path fill="#fff" d="M55 266L62 244L94 205Q98 201 105 203L183 183L296 212L217 238L180 277Z" />
    <path fill="url(#visitWhite)" d="M54 267L62 244L94 205L211 237L181 277V316Q180 324 172 321L57 285Q52 283 54 267Z" />
    <path fill="url(#visitGlass)" d="M70 244L98 210L201 239L177 272Z" />
    <path fill="#fff" opacity=".3" d="M100 211L138 222L88 249L71 244Z" />
    <path fill="#255bcc" d="M183 284L303 244V261L183 302Z" />
    <path fill="#153c76" d="M189 273L215 242L232 236V262Z" />
    <path fill="none" stroke="#9eb9cf" d="M239 232V299M191 274V311" />
    <path fill="#2356ca" d="M54 267L181 304V317L54 279Z" />
    <path stroke="#283d56" strokeWidth="9" d="M84 270L149 289" />
    <path stroke="#ffe490" strokeWidth="8" d="M59 260L77 265M156 289L175 294" />
    <path stroke="#fff" strokeWidth="6" d="M104 287L125 294" />
    <rect x="181" y="261" width="12" height="16" rx="4" fill="#243e5e" />
    <text transform="translate(243 253) skewY(-18)" fontSize="10" fontWeight="800" fill="#b91c1c">FieldNexa</text>
    {[ [209,309], [284,283] ].map(([x,y]) => <g key={x} transform={`translate(${x} ${y}) skewY(-16)`}>
      <ellipse rx="14" ry="18" fill="#182f49" /><ellipse rx="8" ry="11" fill="#ccdeed" /><ellipse rx="4" ry="6" fill="#718ca8" />
    </g>)}
    <path stroke="#557491" strokeWidth="4" d="M145 204L230 227M175 196L260 219" />
    <path stroke="#ffae47" strokeWidth="5" d="M137 198L235 224M161 191L259 217" />
  </g>;
}

export default function DoorstepScene() {
  return <svg className="doorstep-scene" viewBox="0 0 640 360" aria-hidden="true" focusable="false">
    <defs>
      <linearGradient id="visitWhite" x2=".3" y2="1"><stop stopColor="#fff" /><stop offset="1" stopColor="#e6effb" /></linearGradient>
      <linearGradient id="visitSide" x2=".2" y2="1"><stop stopColor="#94b6d9" /><stop offset="1" stopColor="#daeafa" /></linearGradient>
      <linearGradient id="visitGlass" x2="1" y2="1"><stop stopColor="#183f73" /><stop offset=".6" stopColor="#548cbb" /><stop offset="1" stopColor="#a6e0f9" /></linearGradient>
      <linearGradient id="visitBlue" x2=".8" y2="1"><stop stopColor="#438dff" /><stop offset="1" stopColor="#1743aa" /></linearGradient>
      <radialGradient id="visitLeaf" cx=".2" cy=".2" r=".85"><stop stopColor="#beeb96" /><stop offset="1" stopColor="#399e84" /></radialGradient>
      <filter id="visitBlur" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="7" /></filter>
    </defs>
    <ellipse cx="326" cy="279" rx="270" ry="50" filter="url(#visitBlur)" fill="#608abe" opacity=".23" />
    <path d="M38 232L268 154L608 229V241L345 347L38 244Z" fill="#b7d1ef" />
    <path d="M38 232L292 141L608 229L345 335Z" fill="url(#visitWhite)" />
    <path d="M45 232L289 146L596 229L508 264L144 263Z" fill="#c3ebd6" />
    <Tree x={122} y={233} scale={1.04} />
    <Tree x={557} y={236} scale={.84} />
    <g>
      <path d="M178 68L353 114V286L178 235Z" fill="url(#visitWhite)" />
      <path d="M353 114L508 66V228L353 286Z" fill="url(#visitSide)" />
      <path d="M169 65L352 111L517 61V73L352 125L169 76Z" fill="#7196c1" />
      <path d="M169 65L328 20L517 61L352 113Z" fill="white" />
      <path d="M199 64L329 29L481 62L352 101Z" fill="#dceafa" />
      <path d="M199 64L329 29L481 62L452 65L329 38L218 69Z" fill="#b8cee6" />
      <g transform="translate(198 98) skewY(15)">
        <rect width="132" height="55" fill="url(#visitGlass)" stroke="white" strokeWidth="5" />
        <path d="M8 54L55 2H84L37 54Z" fill="white" opacity=".19" />
        <path d="M44 0V55M88 0V55" stroke="white" strokeWidth="4" />
        <rect x="14" y="82" width="58" height="64" fill="#b47a45" />
        <path d="M25 82V146M36 82V146M47 82V146M58 82V146" stroke="#e5ac69" strokeWidth="4" />
        <rect x="87" y="82" width="44" height="52" fill="url(#visitGlass)" />
      </g>
      <path d="M159 157L341 207V218L159 166Z" fill="#8aabc9" />
      <path d="M159 157L178 151L353 199L341 207Z" fill="white" />
      <g transform="translate(375 125) skewY(-18)">
        <rect x="67" width="50" height="46" fill="url(#visitGlass)" stroke="#f8fbff" strokeWidth="4" />
        <rect y="78" width="117" height="68" fill="url(#visitGlass)" stroke="white" strokeWidth="5" />
        <path d="M92 0V46M38 78V146M78 78V146" stroke="white" strokeWidth="4" />
      </g>
    </g>
    <Tree x={510} y={257} scale={.38} />
    <ServiceVan />
    <g className="visit-pin">
      <path d="M286 73Q267 53 267 42A19 19 0 1 1 305 42Q305 53 286 73" fill="url(#visitBlue)" stroke="white" strokeWidth="3" />
      <circle cx="286" cy="42" r="7" fill="white" />
    </g>
    <ellipse cx="428" cy="298" rx="66" ry="8" fill="#7191b5" filter="url(#visitBlur)" opacity=".45" />
    <g strokeLinecap="round" fill="none">
      <path d="M460 283L399 169L367 295M481 291L424 173L392 303" stroke="#7e97ad" strokeWidth="7" />
      {[0,1,2,3,4].map(i => <path key={i} d={`M${395-6*i} ${187+23*i}l25 7`} stroke="#94acc6" strokeWidth="5" />)}
      <path d="M399 169L367 295M424 173L392 303" stroke="#d6e2ee" strokeWidth="3" />
      <path d="M398 169L425 174" stroke="#ffa52f" strokeWidth="9" />
      <path d="M418 200L432 226L411 256M406 203L390 220L393 238" stroke="#193962" strokeWidth="16" />
      <path d="M393 239L382 237M410 257L397 255" stroke="#112941" strokeWidth="10" />
      <path d="M429 166L440 191L419 200" stroke="#2053bf" strokeWidth="11" />
    </g>
    <path d="M404 155Q419 149 430 162L427 207L394 202L395 168Z" fill="url(#visitBlue)" />
    <path d="M396 198L427 203" stroke="#243957" strokeWidth="7" />
    <rect x="418" y="198" width="13" height="16" rx="3" fill="#d68328" />
    <path d="M407 150L408 160" stroke="#b66941" strokeWidth="11" />
    <ellipse cx="405" cy="138" rx="15" ry="17" fill="#e49b64" />
    <path d="M389 134Q393 111 417 124Q429 130 418 151L410 147L406 135Z" fill="#1e354d" />
    <circle cx="396" cy="139" r="1.8" fill="#132842" />
    <path d="M380 133L392 129Q398 110 417 121Q424 126 423 135Z" fill="url(#visitBlue)" />
    <path d="M363 148L365 134L382 130" fill="none" stroke="white" strokeWidth="6" />
    <path d="M335 126L369 120L380 126L379 141L343 149Z" fill="url(#visitWhite)" stroke="#90abcd" />
    <ellipse cx="340" cy="137" rx="10" ry="13" fill="#254667" />
    <ellipse cx="339" cy="137" rx="5" ry="8" fill="#0e243a" />
    <circle cx="337" cy="134" r="2" fill="#8dcfff" />
    <circle className="visit-light" cx="356" cy="138" r="4" stroke="white" strokeWidth="1.5" />
    <g className="visit-arm" strokeLinecap="round">
      <path d="M406 168L391 185L379 163" fill="none" stroke="#e49b64" strokeWidth="11" />
      <path d="M406 168L396 180" stroke="#2868de" strokeWidth="17" />
      <g className="visit-tool">
        <path d="M368 143L380 165" stroke="#4b6785" strokeWidth="3" />
        <path d="M375 156L383 171" stroke="#ff941d" strokeWidth="8" />
        <path d="M373 155L380 168" stroke="#ffe88c" strokeWidth="2" />
      </g>
      <circle cx="379" cy="163" r="6" fill="#f4b77f" />
    </g>
    <g className="visit-check">
      <circle cx="357" cy="93" r="19" fill="#15b77d" stroke="white" strokeWidth="3" />
      <path d="M348 93L355 100L366 86" fill="none" stroke="white" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
    </g>
    <g transform="translate(459 298) skewY(12)">
      <path d="M10 0V-9H30V0" stroke="#334b66" strokeWidth="5" fill="none" />
      <rect width="44" height="25" rx="4" fill="#f08a26" />
      <path d="M0 9H44" stroke="#844c2a" strokeWidth="3" />
      <rect x="18" y="6" width="8" height="8" fill="white" />
    </g>
  </svg>;
}
