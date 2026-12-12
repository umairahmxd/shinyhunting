// Pokémon names (National Dex #1-1025, Gen 1-9) and the "what are you hunting?" menu.
// Shared by the phone page and the PC tracker.

const POKEMON = (
  // Gen 1
  "Bulbasaur|Ivysaur|Venusaur|Charmander|Charmeleon|Charizard|Squirtle|Wartortle|Blastoise|Caterpie|" +
  "Metapod|Butterfree|Weedle|Kakuna|Beedrill|Pidgey|Pidgeotto|Pidgeot|Rattata|Raticate|" +
  "Spearow|Fearow|Ekans|Arbok|Pikachu|Raichu|Sandshrew|Sandslash|Nidoran♀|Nidorina|" +
  "Nidoqueen|Nidoran♂|Nidorino|Nidoking|Clefairy|Clefable|Vulpix|Ninetales|Jigglypuff|Wigglytuff|" +
  "Zubat|Golbat|Oddish|Gloom|Vileplume|Paras|Parasect|Venonat|Venomoth|Diglett|" +
  "Dugtrio|Meowth|Persian|Psyduck|Golduck|Mankey|Primeape|Growlithe|Arcanine|Poliwag|" +
  "Poliwhirl|Poliwrath|Abra|Kadabra|Alakazam|Machop|Machoke|Machamp|Bellsprout|Weepinbell|" +
  "Victreebel|Tentacool|Tentacruel|Geodude|Graveler|Golem|Ponyta|Rapidash|Slowpoke|Slowbro|" +
  "Magnemite|Magneton|Farfetch'd|Doduo|Dodrio|Seel|Dewgong|Grimer|Muk|Shellder|" +
  "Cloyster|Gastly|Haunter|Gengar|Onix|Drowzee|Hypno|Krabby|Kingler|Voltorb|" +
  "Electrode|Exeggcute|Exeggutor|Cubone|Marowak|Hitmonlee|Hitmonchan|Lickitung|Koffing|Weezing|" +
  "Rhyhorn|Rhydon|Chansey|Tangela|Kangaskhan|Horsea|Seadra|Goldeen|Seaking|Staryu|" +
  "Starmie|Mr. Mime|Scyther|Jynx|Electabuzz|Magmar|Pinsir|Tauros|Magikarp|Gyarados|" +
  "Lapras|Ditto|Eevee|Vaporeon|Jolteon|Flareon|Porygon|Omanyte|Omastar|Kabuto|" +
  "Kabutops|Aerodactyl|Snorlax|Articuno|Zapdos|Moltres|Dratini|Dragonair|Dragonite|Mewtwo|" +
  "Mew|" +
  // Gen 2
  "Chikorita|Bayleef|Meganium|Cyndaquil|Quilava|Typhlosion|Totodile|Croconaw|Feraligatr|" +
  "Sentret|Furret|Hoothoot|Noctowl|Ledyba|Ledian|Spinarak|Ariados|Crobat|Chinchou|" +
  "Lanturn|Pichu|Cleffa|Igglybuff|Togepi|Togetic|Natu|Xatu|Mareep|Flaaffy|" +
  "Ampharos|Bellossom|Marill|Azumarill|Sudowoodo|Politoed|Hoppip|Skiploom|Jumpluff|Aipom|" +
  "Sunkern|Sunflora|Yanma|Wooper|Quagsire|Espeon|Umbreon|Murkrow|Slowking|Misdreavus|" +
  "Unown|Wobbuffet|Girafarig|Pineco|Forretress|Dunsparce|Gligar|Steelix|Snubbull|Granbull|" +
  "Qwilfish|Scizor|Shuckle|Heracross|Sneasel|Teddiursa|Ursaring|Slugma|Magcargo|Swinub|" +
  "Piloswine|Corsola|Remoraid|Octillery|Delibird|Mantine|Skarmory|Houndour|Houndoom|Kingdra|" +
  "Phanpy|Donphan|Porygon2|Stantler|Smeargle|Tyrogue|Hitmontop|Smoochum|Elekid|Magby|" +
  "Miltank|Blissey|Raikou|Entei|Suicune|Larvitar|Pupitar|Tyranitar|Lugia|Ho-Oh|" +
  "Celebi|" +
  // Gen 3
  "Treecko|Grovyle|Sceptile|Torchic|Combusken|Blaziken|Mudkip|Marshtomp|Swampert|" +
  "Poochyena|Mightyena|Zigzagoon|Linoone|Wurmple|Silcoon|Beautifly|Cascoon|Dustox|Lotad|" +
  "Lombre|Ludicolo|Seedot|Nuzleaf|Shiftry|Taillow|Swellow|Wingull|Pelipper|Ralts|" +
  "Kirlia|Gardevoir|Surskit|Masquerain|Shroomish|Breloom|Slakoth|Vigoroth|Slaking|Nincada|" +
  "Ninjask|Shedinja|Whismur|Loudred|Exploud|Makuhita|Hariyama|Azurill|Nosepass|Skitty|" +
  "Delcatty|Sableye|Mawile|Aron|Lairon|Aggron|Meditite|Medicham|Electrike|Manectric|" +
  "Plusle|Minun|Volbeat|Illumise|Roselia|Gulpin|Swalot|Carvanha|Sharpedo|Wailmer|" +
  "Wailord|Numel|Camerupt|Torkoal|Spoink|Grumpig|Spinda|Trapinch|Vibrava|Flygon|" +
  "Cacnea|Cacturne|Swablu|Altaria|Zangoose|Seviper|Lunatone|Solrock|Barboach|Whiscash|" +
  "Corphish|Crawdaunt|Baltoy|Claydol|Lileep|Cradily|Anorith|Armaldo|Feebas|Milotic|" +
  "Castform|Kecleon|Shuppet|Banette|Duskull|Dusclops|Tropius|Chimecho|Absol|Wynaut|" +
  "Snorunt|Glalie|Spheal|Sealeo|Walrein|Clamperl|Huntail|Gorebyss|Relicanth|Luvdisc|" +
  "Bagon|Shelgon|Salamence|Beldum|Metang|Metagross|Regirock|Regice|Registeel|Latias|" +
  "Latios|Kyogre|Groudon|Rayquaza|Jirachi|Deoxys|" +
  // Gen 4
  "Turtwig|Grotle|Torterra|Chimchar|Monferno|Infernape|Piplup|Prinplup|Empoleon|Starly|" +
  "Staravia|Staraptor|Bidoof|Bibarel|Kricketot|Kricketune|Shinx|Luxio|Luxray|Budew|" +
  "Roserade|Cranidos|Rampardos|Shieldon|Bastiodon|Burmy|Wormadam|Mothim|Combee|Vespiquen|" +
  "Pachirisu|Buizel|Floatzel|Cherubi|Cherrim|Shellos|Gastrodon|Ambipom|Drifloon|Drifblim|" +
  "Buneary|Lopunny|Mismagius|Honchkrow|Glameow|Purugly|Chingling|Stunky|Skuntank|Bronzor|" +
  "Bronzong|Bonsly|Mime Jr.|Happiny|Chatot|Spiritomb|Gible|Gabite|Garchomp|Munchlax|" +
  "Riolu|Lucario|Hippopotas|Hippowdon|Skorupi|Drapion|Croagunk|Toxicroak|Carnivine|Finneon|" +
  "Lumineon|Mantyke|Snover|Abomasnow|Weavile|Magnezone|Lickilicky|Rhyperior|Tangrowth|Electivire|" +
  "Magmortar|Togekiss|Yanmega|Leafeon|Glaceon|Gliscor|Mamoswine|Porygon-Z|Gallade|Probopass|" +
  "Dusknoir|Froslass|Rotom|Uxie|Mesprit|Azelf|Dialga|Palkia|Heatran|Regigigas|" +
  "Giratina|Cresselia|Phione|Manaphy|Darkrai|Shaymin|Arceus|" +
  // Gen 5
  "Victini|Snivy|Servine|Serperior|Tepig|Pignite|Emboar|Oshawott|Dewott|Samurott|" +
  "Patrat|Watchog|Lillipup|Herdier|Stoutland|Purrloin|Liepard|Pansage|Simisage|Pansear|" +
  "Simisear|Panpour|Simipour|Munna|Musharna|Pidove|Tranquill|Unfezant|Blitzle|Zebstrika|" +
  "Roggenrola|Boldore|Gigalith|Woobat|Swoobat|Drilbur|Excadrill|Audino|Timburr|Gurdurr|" +
  "Conkeldurr|Tympole|Palpitoad|Seismitoad|Throh|Sawk|Sewaddle|Swadloon|Leavanny|Venipede|" +
  "Whirlipede|Scolipede|Cottonee|Whimsicott|Petilil|Lilligant|Basculin|Sandile|Krokorok|Krookodile|" +
  "Darumaka|Darmanitan|Maractus|Dwebble|Crustle|Scraggy|Scrafty|Sigilyph|Yamask|Cofagrigus|" +
  "Tirtouga|Carracosta|Archen|Archeops|Trubbish|Garbodor|Zorua|Zoroark|Minccino|Cinccino|" +
  "Gothita|Gothorita|Gothitelle|Solosis|Duosion|Reuniclus|Ducklett|Swanna|Vanillite|Vanillish|" +
  "Vanilluxe|Deerling|Sawsbuck|Emolga|Karrablast|Escavalier|Foongus|Amoonguss|Frillish|Jellicent|" +
  "Alomomola|Joltik|Galvantula|Ferroseed|Ferrothorn|Klink|Klang|Klinklang|Tynamo|Eelektrik|" +
  "Eelektross|Elgyem|Beheeyem|Litwick|Lampent|Chandelure|Axew|Fraxure|Haxorus|Cubchoo|" +
  "Beartic|Cryogonal|Shelmet|Accelgor|Stunfisk|Mienfoo|Mienshao|Druddigon|Golett|Golurk|" +
  "Pawniard|Bisharp|Bouffalant|Rufflet|Braviary|Vullaby|Mandibuzz|Heatmor|Durant|Deino|" +
  "Zweilous|Hydreigon|Larvesta|Volcarona|Cobalion|Terrakion|Virizion|Tornadus|Thundurus|Reshiram|" +
  "Zekrom|Landorus|Kyurem|Keldeo|Meloetta|Genesect|" +
  // Gen 6
  "Chespin|Quilladin|Chesnaught|Fennekin|Braixen|Delphox|Froakie|Frogadier|Greninja|Bunnelby|" +
  "Diggersby|Fletchling|Fletchinder|Talonflame|Scatterbug|Spewpa|Vivillon|Litleo|Pyroar|Flabébé|" +
  "Floette|Florges|Skiddo|Gogoat|Pancham|Pangoro|Furfrou|Espurr|Meowstic|Honedge|" +
  "Doublade|Aegislash|Spritzee|Aromatisse|Swirlix|Slurpuff|Inkay|Malamar|Binacle|Barbaracle|" +
  "Skrelp|Dragalge|Clauncher|Clawitzer|Helioptile|Heliolisk|Tyrunt|Tyrantrum|Amaura|Aurorus|" +
  "Sylveon|Hawlucha|Dedenne|Carbink|Goomy|Sliggoo|Goodra|Klefki|Phantump|Trevenant|" +
  "Pumpkaboo|Gourgeist|Bergmite|Avalugg|Noibat|Noivern|Xerneas|Yveltal|Zygarde|Diancie|" +
  "Hoopa|Volcanion|" +
  // Gen 7
  "Rowlet|Dartrix|Decidueye|Litten|Torracat|Incineroar|Popplio|Brionne|Primarina|Pikipek|" +
  "Trumbeak|Toucannon|Yungoos|Gumshoos|Grubbin|Charjabug|Vikavolt|Crabrawler|Crabominable|Oricorio|" +
  "Cutiefly|Ribombee|Rockruff|Lycanroc|Wishiwashi|Mareanie|Toxapex|Mudbray|Mudsdale|Dewpider|" +
  "Araquanid|Fomantis|Lurantis|Morelull|Shiinotic|Salandit|Salazzle|Stufful|Bewear|Bounsweet|" +
  "Steenee|Tsareena|Comfey|Oranguru|Passimian|Wimpod|Golisopod|Sandygast|Palossand|Pyukumuku|" +
  "Type: Null|Silvally|Minior|Komala|Turtonator|Togedemaru|Mimikyu|Bruxish|Drampa|Dhelmise|" +
  "Jangmo-o|Hakamo-o|Kommo-o|Tapu Koko|Tapu Lele|Tapu Bulu|Tapu Fini|Cosmog|Cosmoem|Solgaleo|" +
  "Lunala|Nihilego|Buzzwole|Pheromosa|Xurkitree|Celesteela|Kartana|Guzzlord|Necrozma|Magearna|" +
  "Marshadow|Poipole|Naganadel|Stakataka|Blacephalon|Zeraora|Meltan|Melmetal|" +
  // Gen 8 (and Hisui)
  "Grookey|Thwackey|Rillaboom|Scorbunny|Raboot|Cinderace|Sobble|Drizzile|Inteleon|Skwovet|" +
  "Greedent|Rookidee|Corvisquire|Corviknight|Blipbug|Dottler|Orbeetle|Nickit|Thievul|Gossifleur|" +
  "Eldegoss|Wooloo|Dubwool|Chewtle|Drednaw|Yamper|Boltund|Rolycoly|Carkol|Coalossal|" +
  "Applin|Flapple|Appletun|Silicobra|Sandaconda|Cramorant|Arrokuda|Barraskewda|Toxel|Toxtricity|" +
  "Sizzlipede|Centiskorch|Clobbopus|Grapploct|Sinistea|Polteageist|Hatenna|Hattrem|Hatterene|Impidimp|" +
  "Morgrem|Grimmsnarl|Obstagoon|Perrserker|Cursola|Sirfetch'd|Mr. Rime|Runerigus|Milcery|Alcremie|" +
  "Falinks|Pincurchin|Snom|Frosmoth|Stonjourner|Eiscue|Indeedee|Morpeko|Cufant|Copperajah|" +
  "Dracozolt|Arctozolt|Dracovish|Arctovish|Duraludon|Dreepy|Drakloak|Dragapult|Zacian|Zamazenta|" +
  "Eternatus|Kubfu|Urshifu|Zarude|Regieleki|Regidrago|Glastrier|Spectrier|Calyrex|Wyrdeer|" +
  "Kleavor|Ursaluna|Basculegion|Sneasler|Overqwil|Enamorus|" +
  // Gen 9
  "Sprigatito|Floragato|Meowscarada|Fuecoco|Crocalor|Skeledirge|Quaxly|Quaxwell|Quaquaval|Lechonk|" +
  "Oinkologne|Tarountula|Spidops|Nymble|Lokix|Pawmi|Pawmo|Pawmot|Tandemaus|Maushold|" +
  "Fidough|Dachsbun|Smoliv|Dolliv|Arboliva|Squawkabilly|Nacli|Naclstack|Garganacl|Charcadet|" +
  "Armarouge|Ceruledge|Tadbulb|Bellibolt|Wattrel|Kilowattrel|Maschiff|Mabosstiff|Shroodle|Grafaiai|" +
  "Bramblin|Brambleghast|Toedscool|Toedscruel|Klawf|Capsakid|Scovillain|Rellor|Rabsca|Flittle|" +
  "Espathra|Tinkatink|Tinkatuff|Tinkaton|Wiglett|Wugtrio|Bombirdier|Finizen|Palafin|Varoom|" +
  "Revavroom|Cyclizar|Orthworm|Glimmet|Glimmora|Greavard|Houndstone|Flamigo|Cetoddle|Cetitan|" +
  "Veluza|Dondozo|Tatsugiri|Annihilape|Clodsire|Farigiraf|Dudunsparce|Kingambit|Great Tusk|Scream Tail|" +
  "Brute Bonnet|Flutter Mane|Slither Wing|Sandy Shocks|Iron Treads|Iron Bundle|Iron Hands|Iron Jugulis|Iron Moth|Iron Thorns|" +
  "Frigibax|Arctibax|Baxcalibur|Gimmighoul|Gholdengo|Wo-Chien|Chien-Pao|Ting-Lu|Chi-Yu|Roaring Moon|" +
  "Iron Valiant|Koraidon|Miraidon|Walking Wake|Iron Leaves|Dipplin|Poltchageist|Sinistcha|Okidogi|Munkidori|" +
  "Fezandipiti|Ogerpon|Archaludon|Hydrapple|Gouging Fire|Raging Bolt|Iron Boulder|Iron Crown|Terapagos|Pecharunt"
).split("|");

const GENS = [
  { from: 1, to: 151, label: "Gen 1 · Kanto" },
  { from: 152, to: 251, label: "Gen 2 · Johto" },
  { from: 252, to: 386, label: "Gen 3 · Hoenn" },
  { from: 387, to: 493, label: "Gen 4 · Sinnoh" },
  { from: 494, to: 649, label: "Gen 5 · Unova" },
  { from: 650, to: 721, label: "Gen 6 · Kalos" },
  { from: 722, to: 809, label: "Gen 7 · Alola" },
  { from: 810, to: 905, label: "Gen 8 · Galar & Hisui" },
  { from: 906, to: 1025, label: "Gen 9 · Paldea" },
];

const dexNo = n => "#" + String(n).padStart(3, "0");

// Shiny sprites from PokéAPI's public sprite collection. The browser loads them
// from GitHub when the page opens; nothing is saved in this folder.
const SPRITES = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon";

// Shows the animated Black/White-style shiny sprite, falling back to a still
// one. Its .sprite-box only appears once a sprite has loaded.
function showShinySprite(img, dex, maxPx) {
  const key = dex ? String(dex) : "";
  if (img.dataset.dex === key) return; // already showing this one
  img.dataset.dex = key;
  img.onload = img.onerror = null;
  const box = img.closest(".sprite-box");
  if (box) box.classList.remove("on");
  if (!dex) { img.removeAttribute("src"); return; }
  const urls = [`${SPRITES}/versions/generation-v/black-white/animated/shiny/${dex}.gif`, `${SPRITES}/shiny/${dex}.png`];
  let i = 0;
  img.onerror = () => { if (++i < urls.length) img.src = urls[i]; };
  img.onload = () => {
    const w = img.naturalWidth, h = img.naturalHeight;
    const s = Math.min(3, Math.max(1, Math.floor((maxPx / Math.max(w, h)) * 2) / 2));
    img.style.width = w * s + "px";
    img.style.height = h * s + "px";
    if (box) box.classList.add("on");
  };
  img.src = urls[0];
}

function pkFold(s) {
  return s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "")
    .replace(/♀/g, " f").replace(/♂/g, " m").replace(/[^a-z0-9 ]/g, "");
}

// Opens the picker. onPick gets { dex, name } (dex is null for a typed-in name).
function openPokemonPicker({ current, onPick }) {
  const wrap = document.createElement("div");
  wrap.className = "pk-backdrop";
  wrap.innerHTML = `
    <div class="pk-sheet" role="dialog" aria-modal="true" aria-label="Choose what you're hunting">
      <div class="pk-head">
        <span class="eyebrow">What are you hunting?</span>
        <button class="pk-close" type="button" aria-label="Close">&times;</button>
      </div>
      <input class="pk-search" type="search" placeholder="Search a name or dex number" autocomplete="off" spellcheck="false">
      <div class="pk-list" role="listbox"></div>
    </div>`;
  document.body.appendChild(wrap);

  const input = wrap.querySelector(".pk-search");
  const list = wrap.querySelector(".pk-list");
  let rows = [], items = [], active = -1;

  const close = () => { wrap.remove(); document.removeEventListener("keydown", onKey, true); };
  const choose = item => { close(); onPick(item); };

  function setActive(i, center) {
    if (!rows.length) return;
    i = Math.max(0, Math.min(rows.length - 1, i));
    if (rows[active]) rows[active].classList.remove("active");
    active = i;
    rows[i].classList.add("active");
    rows[i].scrollIntoView({ block: center ? "center" : "nearest" });
  }

  function addRow(item, label) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pk-row";
    if (current && current.name && item.name === current.name) b.classList.add("current");
    b.innerHTML = '<span class="pk-no"></span><span class="pk-name"></span>';
    b.querySelector(".pk-no").textContent = item.dex ? dexNo(item.dex) : "+";
    b.querySelector(".pk-name").textContent = label || item.name;
    b.onclick = () => choose(item);
    b.onpointermove = () => { const i = rows.indexOf(b); if (i !== active) setActive(i); };
    list.appendChild(b);
    rows.push(b);
    items.push(item);
  }

  function addGroup(text) {
    const h = document.createElement("div");
    h.className = "pk-group";
    h.textContent = text;
    list.appendChild(h);
  }

  function render() {
    const q = input.value.trim();
    const fq = pkFold(q);
    const num = /^#?\d+$/.test(q) ? String(parseInt(q.replace("#", ""), 10)) : null;
    list.innerHTML = "";
    rows = []; items = []; active = -1;

    if (!q) {
      for (const g of GENS) {
        addGroup(g.label);
        for (let n = g.from; n <= g.to; n++) addRow({ dex: n, name: POKEMON[n - 1] });
      }
      const cur = current && current.name ? rows.findIndex(r => r.classList.contains("current")) : -1;
      setActive(cur >= 0 ? cur : 0, cur >= 0);
      return;
    }

    const hits = [];
    POKEMON.forEach((name, i) => {
      const dex = i + 1, f = pkFold(name);
      let rank = -1;
      if (num !== null) rank = String(dex) === num ? 0 : String(dex).startsWith(num) ? 1 : -1;
      else if (f.startsWith(fq)) rank = 0;
      else if (f.includes(fq)) rank = 1;
      if (rank >= 0) hits.push({ dex, name, rank });
    });
    hits.sort((a, b) => a.rank - b.rank || a.dex - b.dex);
    hits.forEach(h => addRow({ dex: h.dex, name: h.name }));
    if (num === null && !hits.some(h => pkFold(h.name) === fq)) {
      addRow({ dex: null, name: q.slice(0, 40) }, `Use "${q.slice(0, 40)}"`);
    }
    if (!rows.length) list.innerHTML = '<div class="pk-empty">Nothing matches that</div>';
    else setActive(0);
  }

  function onKey(e) {
    if (e.key === "Escape") { e.preventDefault(); close(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); setActive(active + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive(active - 1); }
    else if (e.key === "Enter" && items[active]) { e.preventDefault(); choose(items[active]); }
  }

  input.addEventListener("input", render);
  document.addEventListener("keydown", onKey, true);
  wrap.querySelector(".pk-close").onclick = close;
  wrap.addEventListener("pointerdown", e => { if (e.target === wrap) close(); });
  render();
  input.focus({ preventScroll: true });
}
