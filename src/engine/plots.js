/* СМЫСЛЫ. Готовых сцен здесь нет: для каждого смысла названо только, кто участвует, что делает, с чем и где.
   Один макет — один смысл: одно дело и не больше одной вещи-символа, без которой смысл не читается.
   Саму сцену каждый раз складывает рассказчик (story.js), слово в смыслы переводит ../meaning.js. */
/* ── смыслы: ключ | название | земля | главные | с кем | что делают | вещь-символ | знак на платформе | святыня, если живых изображать нельзя ── */
export const FRAMES = Object.fromEntries(`mercy|Милосердие|grass|man woman elder|kid girl dog cat lamb|share share water water||star|
faith|Вера|stone|man elder woman|kid|pray pray read|mosque|star|mosque
kaaba|Кааба|sand|man woman elder|kid|pray|kaaba|star|kaaba
quran|Коран|grass|elder woman man|kid girl|read|lampT|star|rehal
palm|Оазис|sand|man elder|camel lamb kid|share water:camel|palm|star|palm
moon|Луна|grass|man woman kid|cat owl girl|rest read|moon|moon|moon
star|Звезда|grass|elder man kid|kid girl|rest read|star|star|star
light|Свет|grass|elder woman man|kid girl|light read||star|candle
lion|Лев|sand|lion|cub cub lioness kid|pride tend:lion||paw|
rose|Роза|grass|girl woman man|rose|garden give||rose|
flower|Цветы|grass|girl woman kid|daisy|garden give||rose|
tulip|Тюльпаны|grass|girl woman|tulip|garden give||rose|
lily|Лилия|grass|woman girl|lily|garden||rose|lily
jasmine|Жасмин|grass|woman girl|jasmine|garden||rose|jasmine
sunflower|Подсолнух|grass|man woman|sunflower|garden||rose|
sun|Солнце|grass|kid girl man|dog lamb|play|sunrise|star|
eagle|Орёл|stone|eagle|man eagle|falcon pride||crown|
dove|Голубь мира|grass|girl kid woman|dove|birds||heart|
bird|Птица|grass|kid girl elder|bird|birds||leaf|
swan|Лебедь|grass|girl woman|swan|birds||heart|
gull|Море|sand|man|kid|rest|ship|star|
wolf|Волк|stone|wolf|wolf wolf|pride|moon|paw|
horse|Конь|grass|man kid|horse|ride tend water||star|
deer|Олень|grass|deer|deer kid|pride tend||leaf|
lamb|Пастух|grass|man kid elder|lamb|tend hold||paw|
bear|Медведь|grass|bear|bear|pride|hive|paw|
camel|Караван|sand|man elder|camel|ride tend|palm|star|
cat|Кошка|grass|girl woman elder|cat|tend water hold||paw|
dog|Друг|grass|kid man girl|dog|tend water play||paw|
sea|Море|sand|man elder|kid|rest|ship|star|ship
pearl|Жемчужина|sand|girl woman|kid|rest|shell|rose|
gem|Самоцвет|stone|man elder|kid|craft|gem|crown|
mount|Горы|grass|man kid|eagle|rest|mount|star|mount
hero|Герой|stone|man|horse|guard ride||crown|sword
crown|Правитель|stone|man|kid|guard|crown|crown|crown
win|Победа|grass|man kid|kid|give|cup|crown|
book|Мудрость|grass|elder woman man|kid girl|read|books|star|
life|Жизнь|grass|man woman elder|kid girl|plant||leaf|
heart|Любовь|grass|man|woman|give rest|heart|heart|
mother|Мама|grass|woman|kid girl|hold hold play read||heart|
father|Папа|grass|man|kid|plant play read||star|
family|Семья|grass|man woman|kid girl elder|tea share|house|heart|
home|Дом|grass|woman man elder|kid cat|tea rest|house|heart|
yurt|Юрта|grass|elder man woman|kid lamb|tea music|yurt|star|
church|Свет|grass|woman man elder|kid|light read|church|star|
garden|Сад|grass|woman man elder|kid girl|plant garden|apple|leaf|apple tree
castle|Крепость|stone|man|horse|guard|castle|crown|castle
music|Музыка|grass|elder man girl|kid girl|music||star|
craft|Мастер|grass|man elder woman|kid|craft||star|
harvest|Урожай|grass|man woman|kid girl|share|sheaf|leaf|
kid|Детство|grass|kid girl|kid girl dog|play||heart|`.split('\n').map(l => { const f = l.split('|').map(s => s.trim()), w = (s) => s ? s.split(/\s+/) : []; return [f[0], { title: f[1], land: f[2], who: w(f[3]), pals: w(f[4]), acts: w(f[5]), set: w(f[6]), sign: f[7], relic: w(f[8]) }]; }));
/** какой из смыслов слова берёт предложение номер turn */
export const topicAt = (topics, turn) => { const l = topics.filter(t => FRAMES[t]); return l.length ? l[((turn % l.length) + l.length) % l.length] : 'garden'; };
/** сюжет словами: что делают и кто */
const ACC = { dog: 'собаку', cat: 'кошку', lamb: 'барашка', horse: 'коня', deer: 'оленя', camel: 'верблюда', cub: 'львёнка', lion: 'льва', lioness: 'львицу', eagle: 'орла', baby: 'малыша' }, TALE = {
  share: (a, b) => `${a} и ${b} делят хлеб`, water: (a, b, B) => `${a} поит ${ACC[B] || b}`, tend: (a, b, B) => `${a} гладит ${ACC[B] || b}`, read: (a, b) => b ? `${a} и ${b} читают` : `${a} читает`, pray: () => 'молитва', garden: (a) => `${a} растит цветы`, plant: (a, b) => b ? `${a} и ${b} сажают дерево` : `${a} сажает дерево`,
  tea: () => 'чаепитие', fire: () => 'у костра', play: (a, b) => `${a} и ${b} играют`, give: (a, b) => `${a} и ${b}: подарок`, hold: (a, b, B) => B === 'baby' ? 'мама с малышом' : `${a} бережёт ${ACC[B] || b}`, rest: (a, b) => `${a} и ${b} отдыхают`, guard: () => 'страж с мечом', ride: (a, b, B) => `${a} и ${b} в пути`, craft: () => 'мастер за работой', music: () => 'музыка', birds: (a) => `${a} кормит птиц`, falcon: () => 'охотник с орлом', light: (a) => `${a} зажигает свет`, pride: (a, b, B, A) => A === B || !b ? `${a}` : `${a} и ${b}` };
const PAIR = { 'девочка и девочка': 'две девочки', 'мальчик и мальчик': 'два мальчика', 'мужчина и мужчина': 'двое мужчин', 'женщина и женщина': 'две женщины', 'дедушка и дедушка': 'два дедушки' };
export const tale = (info) => { const t = (info.acts || []).map((act, i) => { const [A, B] = (info.say[i] || []).slice(1); return TALE[act] ? TALE[act](NAMES[A] || A, NAMES[B] || B, B, A).replace(/^\S+ и [^\s:]+/, (m) => PAIR[m] || m) : ''; }).filter(Boolean); return t.length ? t : (info.say || []).flat().map(n => NAMES[n] || n); };
/** как фигуры называются на карточках */
export const NAMES = { lion: 'лев', lioness: 'львица', cub: 'львёнок', horse: 'конь', wolf: 'волк', dog: 'собака', cat: 'кошка', deer: 'олень', gazelle: 'газель', lamb: 'барашек', bear: 'медведь', camel: 'верблюд', dove: 'голубь', eagle: 'орёл', falcon: 'сокол', bird: 'птица', swallow: 'ласточка', gull: 'чайка', swan: 'лебедь', owl: 'сова',
  rose: 'розы', roseBig: 'роза', tulip: 'тюльпаны', lily: 'лилия', jasmine: 'жасмин', poppy: 'маки', sunflower: 'подсолнух', daisy: 'ромашки', lotus: 'лотос', mother: 'мама с ребёнком', father: 'папа с ребёнком', couple: 'двое', family: 'семья', mosque: 'мечеть', kaaba: 'Кааба', rehal: 'Коран', moon: 'полумесяц', star: 'звезда', sunrise: 'восход', mount: 'горы',
  yurt: 'юрта', house: 'дом', church: 'храм', castle: 'крепость', lighthouse: 'маяк', crown: 'корона', sword: 'меч и щит', heart: 'сердце', candle: 'свечи', gem: 'самоцвет', cup: 'кубок', ship: 'корабль', shell: 'жемчужина', palm: 'пальма', tree: 'дерево', apple: 'яблоня', books: 'книги', cypress: 'кипарис', bush: 'куст', stone: 'камень', grass: 'трава', bloomlet: 'цветок', man: 'мужчина', woman: 'женщина', elder: 'дедушка', kid: 'мальчик', girl: 'девочка', baby: 'малыш', seat: 'сиденье', well: 'колодец', sack: 'мешок', bucket: 'ведро', basket: 'корзина', jug: 'кувшин', stump: 'пень', bread: 'хлеб', table: 'стол', block: 'камень', bowl: 'миска', lampT: 'лампада', book: 'книга', rug: 'коврик', pot: 'горшок', can: 'лейка', bench: 'скамья', fence: 'забор', sheaf: 'сноп', hive: 'улей', pond: 'пруд', log: 'бревно', cairn: 'камни', step: 'ступени', chest: 'сундук', sapling: 'саженец', spade: 'лопата', teapot: 'чайник', cauldron: 'казан', fire: 'костёр', ball: 'мяч', cubes: 'кубики', gift: 'подарок', cradle: 'колыбель', cushion: 'подушка', dombra: 'домбра', globe: 'глобус', scroll: 'свиток', wheel: 'гончарный круг', vase: 'ваза', anvil: 'наковальня', blade: 'меч', staff: 'посох', cup: 'чашка' };
/** какое растение подходит слову: из списка выбирает случай, поэтому каждый запуск — другое */
const KIN = { rose: 'rose', flower: 'sakura tulip jasmine magnolia rose', tulip: 'tulip', lily: 'magnolia tulip', jasmine: 'jasmine', sunflower: 'tulip jasmine', heart: 'rose sakura', mother: 'rose sakura magnolia tulip', garden: 'sakura magnolia tree', life: 'tree sakura bonsai', family: 'tree sakura magnolia', home: 'tree sakura bush',
  mercy: 'tree tree jasmine sakura', faith: 'tree jasmine magnolia', kaaba: 'tree bonsai', quran: 'tree jasmine', light: 'tree jasmine sakura', moon: 'jasmine sakura tree', star: 'jasmine tree', church: 'jasmine sakura tree', dove: 'sakura magnolia tree', swan: 'magnolia sakura', pearl: 'magnolia jasmine', gem: 'magnolia rose', bird: 'sakura tree', kid: 'sakura tree bush', sun: 'sakura tree',
  lion: 'tree tree bonsai', wolf: 'tree bonsai', bear: 'tree bush', horse: 'tree bonsai', eagle: 'tree bonsai', deer: 'tree bush', lamb: 'tree sakura', camel: 'tree bonsai', palm: 'tree bonsai', hero: 'tree bonsai', crown: 'tree magnolia', castle: 'tree bonsai', win: 'tree magnolia', father: 'tree bonsai', mount: 'bonsai tree', sea: 'bonsai tree', gull: 'bonsai tree' };
export const speciesOf = (topics) => (KIN[topics.find(t => KIN[t])] || 'tree sakura bonsai magnolia').split(' ');
