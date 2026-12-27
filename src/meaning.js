/* Смысл слова → сюжет мини-макета. Всё внутри приложения, без интернета.
   Строка словаря: написания | значение | сюжеты (первый — главный, см. engine/plots.js).
   * — имена пророков и их сподвижников: только мечеть, Кааба, Коран, луна, пальмы, корабль и сады, без людей и животных.
   ~ — святые слова: люди без лиц в сюжетах милости — хлеб, вода, молитва, чтение. */
const DICT = `
*расул наби رسول نبي|посланник|faith,moon
*адам آدم adam|первый человек|garden,palm
~аллах الله allah|имя Всевышнего|mercy,faith,kaaba,quran
~бисмиллях бисмиллах бисмилла بسمالله bismillah بسماللهالرحمنالرحيم|с именем Аллаха|mercy,quran,faith
*мухаммад мухаммед магомед магомет мохаммед мухамед محمد muhammad mohammed|восхваляемый|faith,palm,moon
*ахмад ахмед ахмет احمد ahmad ahmed ahmet|достойный похвалы|faith,moon
*махмуд محمود mahmud|прославленный|faith,moon
*мустафа مصطفى مصطفي mustafa|избранный|faith,moon
~коран қуран куран القران قران quran koran|священная книга|quran,mercy,faith
~мекка кааба меккe مكه كعبه الكعبه mecca kaaba|святыня|kaaba,palm,mercy
~хадж хаджи қажы кажы حج hajj haji|паломничество|kaaba,mercy,palm
~ислам اسلام الاسلام islam|покорность Всевышнему, мир|mercy,faith,quran
~машаллах машалла ماشاءالله mashallah mashaallah|так пожелал Аллах|mercy,faith,palm
~альхамдулиллах алхамдулилла الحمدلله alhamdulillah|хвала Аллаху|mercy,quran,faith
~субханаллах سبحانالله subhanallah|пречист Аллах|faith,moon,mercy
~аллахуакбар اللهاكبر allahuakbar|Аллах велик|faith,kaaba,mercy
~иншаллах иншалла انشاءالله inshallah|если пожелает Аллах|faith,moon,mercy
~лаилахаиллаллах لاالهالاالله|нет божества, кроме Аллаха|faith,kaaba,quran
~иман ايمان iman|вера|faith,mercy,quran
~намаз салят صلاه namaz|молитва|faith,quran
~дуа дұға دعاء dua|мольба|faith,quran,moon
~рамадан рамазан ораза ураза رمضان ramadan ramazan|священный месяц поста|mercy,moon,faith,quran
~айт ид ураза-байрам курбан курбанайт оразаайт عيد eid|праздник|mercy,moon,faith
~сабр сабыр صبر sabr|терпение|mercy,palm,faith
~мечеть мешит مسجد masjid mosque|дом молитвы|faith,mercy,palm
~жума джума джумма جمعه|пятница, день общей молитвы|faith,mercy,moon
~мадина медина المدينه مدينه madina medina|город Пророка|faith,palm,mercy
*марьям мариям мирьям مريم maryam mariyam|мать пророка Исы, к ней склонилась финиковая пальма|palm,moon
*иса عيسى عيسي|имя пророка|palm,light
*ибрахим ибрагим ибраим ابراهيم ibrahim|пророк, возводивший Каабу|kaaba,star
*исмаил исмагил смагул اسماعيل ismail|Бог услышал|kaaba,palm
*юсуф юсуп жусуп يوسف yusuf|Бог прибавит; ему снились звёзды|star,moon
*юнус жунус يونس yunus|имя пророка, которого спасло море|sea,moon
*муса موسى موسي musa|взятый из воды|sea,mount
*нух ной نوح nuh noah|покой; построил ковчег|sea,mount
*сулейман сулеймен سليمان suleyman suleiman соломон|мир|crown,garden
*дауд давуд داود daud davud|любимый|crown,star
*идрис ادريس idris|изучающий|quran,light
*ильяс الياس ilyas|имя пророка|mount,light
*билал بلال bilal|первый, кто звал людей на молитву|faith,moon
*умар омар гумар عمر umar omar|долгая жизнь|garden,faith
*усман осман гусман عثمان usman osman|один из праведных халифов|faith,mount
*али علي ali|возвышенный|mount,hero
*хасан хусейн хусаин حسن حسين hasan husein hussein|прекрасный|garden,moon
*хадиджа хадича خديجه khadija hatice|первая из уверовавших|jasmine,moon
*фатима фатма патима бибифатима فاطمه fatima fatma|дочь Пророка|lily,moon
*аиша айша айшат عائشه aisha ayse|живущая|jasmine,moon
*зейнеп зайнаб زينب zeynep zainab|душистый цветок|jasmine,moon
*абдулла абдуллах عبدالله abdullah|раб Аллаха|faith,moon
*рахман рахим абдурахман رحمن الرحمن رحيم rahman rahim|милостивый|faith,garden
иисус христос исус jesus christ|Спаситель|church,light
бог господь господи god|Всевышний|light,dove
ангел ангелина анжела angel angelina анжелика|ангел, вестник|dove,light
церковь храм church|дом молитвы|church,light
пасха воскресение easter|праздник Воскресения|church,lamb
рождество christmas|праздник Рождества|star,church
молитва аминь pray amen|молитва|light,church
будда buddha|пробуждённый|lily,mount
арслан аслан руслан раслан арыслан арыстан арысланбек ارسلان اسلان arslan aslan ruslan|лев|lion
асад асадулла اسد asad|лев|lion
хайдар гайдар хайдер حيدر haydar|лев|lion,hero
хамза حمزه hamza|сильный, как лев|lion,hero
лев лева лёва леон леонид леонард леонардо леонтий لليون leo leon lion|лев|lion
шерхан шерзод шер шир شير sher|лев|lion,crown
тигр барс барыс ильбарс тигран|барс, большая кошка|lion,mount
роза розалия розa роуз раушан роксана ورده روزا rosa rose|роза|rose
роман рома roman|римлянин|castle,hero
мама мам мамочка мать мамуля ана анам анашым апа امي ام ماما mama mom mother|мама|mother
бабушка бабуля аже әже буба grandma|бабушка|mother,home
папа папочка отец батя тата аке әке ата ابي اب بابا papa dad father baba|папа|father
дедушка дед grandpa|дедушка|father,garden
семья отбасы عائله اسره family|семья|family
сын сынок ұл ул son брат аға ага іні|сын, брат|father,hero
дочь дочка доченька қыз кыз daughter сестра әпке апке сіңлі|дочь, сестра|mother,flower
друг дос friend|друг|dog,home
любовь люба любава любаша люблю махаббат мухаббат мухабат махабат сүйемін حب محبه love amor|любовь|heart,rose
сердце жүрек قلب heart|сердце|heart
муж жена свадьба жених невеста wedding|свадьба|heart,swan
счастье бақыт бахыт бахтияр бахтиёр سعاده happy|счастье|sun,bird
радость куаныш қуаныш шаттык joy|радость|sun,flower
дом үй уй بيت house home ксения оксана аксинья|дом, гостеприимство|home,garden
юрта шаңырақ шанырак|родной очаг|yurt,horse
казахстан қазақстан родина отан kazakhstan|родина|yurt,eagle,sun
россия russia|родина|bear,church
москва moscow|столица|castle,church
алматы алма алмата almaty apple яблоко|яблоко|garden,mount
наурыз нооруз навруз nowruz весна көктем|весна, новый день|flower,yurt
мир бейбітшілік бейбит peace سلام salam салам салем shalom шалом|мир|dove
ирина ира иришка арина ирена irina irene|мир, покой|dove,lily
мирослав мирослава мира miroslav mira|мир и слава|dove,win
салим салима саламат سليم salim|здоровый, мирный|dove,garden
свет жарық жарык نور nur нур нура нури нурия light noor|свет|light,sun
светлана света лана svetlana|свет|light,sun
лена елена алена алёна хелена elena helen alena элина|светлая, факел|light,sun
сауле сәуле saule|луч света|sun,light
анвар انور anvar enver|сияющий|light,star
нурлан nurlan|сияющий|light,mount
нурсултан نورسلطان nursultan|светлый правитель|crown,light
нургуль нургул nurgul|светлый цветок|flower,light
нуржан нуржан nurzhan|светлая душа|light,heart
нурислам нуриддин нуридин nurislam|свет веры|faith,light
вера vera faith|вера|light,church
надежда надя надюша hope|надежда|light,dove
софия софья соня сонечка sofia sophia صوفيا|мудрость|book,star
дана дания данара дэна dana|мудрая|book,star
данис данияр daniyar|знающий|book,mount
мудрость знание білім علم наука|знание|book,light
книга кітап китап كتاب book учитель мұғалім школа|знание|book
солнце күн кун شمس sun шамс кунсулу күнсұлу|солнце|sun
луна ай قمر moon камар|луна|moon
звезда жұлдыз жулдыз юлдуз нежметдин نجمه star yildiz stella стелла|звезда|star,moon
шолпан чолпан чулпан венера зухра venus|утренняя звезда|star,flower
лейла лайла лэйла лейлa ليلى ليلي leyla layla|ночь|moon,jasmine
айгуль айгүл айгул aigul aygul|лунный цветок|moon,flower
айнур айнура ainur aynur|лунный свет|moon,light
айсулу aisulu|лунная красавица|moon,flower
айлин ailin aylin|сияние вокруг луны|moon,star
айбек aibek|лунный князь|moon,crown
айжан aizhan|лунная душа|moon,heart
айдар aidar|достойный|crown,moon
айдын aydin|светлый, ясный|light,moon
алтынай altynay|золотая луна|moon,gem
гульнара гульнар гуля гүлнар гулнора gulnara|цветок граната|flower,garden
гульназ гулназ gulnaz|нежный цветок|flower,rose
гульшат gulshat|радостный цветок|flower,sun
гульмира gulmira|приветливый цветок|flower,garden
гульзар гулзар gulzar|цветник|garden,flower
цветок гүл гул زهره ورد flower зара захра|цветок|flower,sun
жасмин ясмин ясмина ياسمين yasmin jasmine|жасмин|jasmine,moon
лилия лиля лили سوسن lily lilia|лилия|lily,swan
сусанна сюзанна susanna|лилия|lily,swan
тюльпан қызғалдақ кызгалдак лала лале tulip|тюльпан|tulip,mount
виолетта азалия камелия ирис маргаритка ромашка|цветок|flower,garden
сад рауза рауза равза бақ garden|сад|garden,flower
дарья даша дария дарья daria|море (перс. «дарья»)|sea,crown
марина марин мариша marina|морская|sea,gull
море теңіз тениз дениз بحر sea deniz толкын толқын океан|море|sea,gull
галина галя galina|тишина, штиль|sea,gull
лариса лара larisa|чайка|gull,sea
маргарита рита марго margarita|жемчужина|pearl,flower
меруерт інжу инжу маржан марджан дурдона لؤلؤ pearl жемчуг перл|жемчужина|pearl,sea
фарид фарида فريد فريده farid farida|единственная жемчужина|pearl,gem
алмаз алмас الماس almaz almas diamond|алмаз|gem,crown
гаухар гаухартас گوهر gauhar|драгоценный камень|gem,rose
алтын altyn золото gold зарина злата zarina|золото|gem,crown
фируза feruza|бирюза|gem,flower
якут рубин изумруд сапфир|драгоценный камень|gem
азиз азиза عزيز aziz aziza|дорогой, ценный|gem,heart
мария маша машенька маруся марьяна maria mary mari|любимая, желанная|heart,lily
анна аня анечка нюра ханна жанна яна иван ваня ваня иоанн ян john ivan anna hanna jana|милость Божья|dove,lily
хабиб хабиба حبيب حبيبه habib|любимый|heart,garden
дильназ дильнара дильнур диля диляра дилара dilara dilnaz|радость сердца|heart,rose
жан джан жансая zhan jan|душа|heart,bird
карина милана милена мила людмила люда carina milana|милая|heart,dove
лада|любимая|heart,flower
тимур темур темір темир темирлан тимурлан тамерлан тимурхан تيمور timur temirlan|железо, крепкий|hero,crown
батыр баатыр батыржан батырбек батыргали герой hero batyr|богатырь|hero,horse
ерлан ерлан erlan|герой|hero,eagle
ержан yerzhan|душа героя|hero,heart
рустам рустем рустэм رستم rustam|богатырь|hero,horse
жасур жасұр|отважный|hero,eagle
санжар sanjar|разящий|hero,horse
андрей андрюша андрюха андреи andrey andrew|мужественный|hero,eagle
александр саша саня шура александра алекс искандер искандар искандэр اسكندر alexander alex aleksandr|защитник людей|hero,castle
алексей алеша алёша леша лёша alexey|защитник|castle,hero
антон антоний anton|вступающий в бой|hero,horse
борис боря boris|борец|hero,wolf
марк мартин мартa mark|посвящённый Марсу, воин|hero,castle
арсен арсений senya arsen|мужественный|hero,eagle
игорь igor|воинственный|hero,horse
егор георгий юрий юра гоша жора юрий george|земледелец|garden,horse
дмитрий дима димa митя dmitry|от Деметры, богини урожая|garden,sunflower
артем артём тема темка artem|невредимый|life,hero
виталий виталик виталина vitaly|жизнь|life,sun
зоя ева хава eva eve zoe life жизнь өмір حياه|жизнь|life,flower
анастасия настя настюша стася anastasia|возвращённая к жизни|life,flower
ренат ринат рената renat renata|рождённый заново|life,sun
валентин валентина валя valentin|сильный, здоровый|life,heart
валерий валерия валера лера valeria|бодрый, крепкий|sun,life
николай коля николa никола николас nikolay nicholas|победа народа|win,hero
никита nikita|победитель|win,hero
виктор виктория вика витя victor victoria|победа|win,crown
вероника ника veronika nika|несущая победу|win,flower
победа жеңіс женис نصر зафар мансур منصور victory win|победа|win,eagle
станислав стас ярослав ярослава святослав вячеслав слава ростислав всеволод stanislav slava|слава|win,sun
степан стефан стефания stepan|венец|crown,win
владимир вова володя володька владислав влад владислава vladimir|владеющий миром и славой|crown,dove
василий вася василиса базиль vasily|царственный|crown,castle
евгений евгения женя eugene|благородный|crown,rose
кирилл кира cyril kirill|повелитель, госпожа|crown,castle
амир амира эмир амирхан амірхан امير اميره amir emir amira|повелитель|crown,horse
султан султана سلطان sultan|властелин|crown,lion
хан ханзада шах шахзода khan shah мирза мырза|правитель|crown,eagle
малик малика ملك ملكه malik malika царь король королева king queen|правитель|crown,castle
бекзат бекзод бек bek|сын князя|crown,horse
раиса рая raisa|лёгкая; по-арабски — предводительница|flower,crown
сергей сережа серёжа серега сергий sergey|высокочтимый|crown,eagle
екатерина катя катюша катерина kate catherine ekaterina|чистая|lily,swan
алиса алина аделина алисия adelina alice alina|благородная|crown,rose
ольга олег оля olga oleg|святая, мудрая|light,book
татьяна таня танюша tatiana|устроительница, хозяйка|home,garden
наталья наташа наталия natalia|родная|home,star
полина поля polina|солнечная|sun,flower
диана diana|богиня луны и охоты|moon,deer
тамара тома tamara|финиковая пальма|palm,crown
асия asiya|утешающая|palm,flower
петр пётр петя петруша peter|камень, скала|mount,castle
павел паша павлик pavel paul|малый|bird,garden
константин костя konstantin|стойкий|castle,mount
максим макс maxim max|величайший|mount,crown
михаил миша мишка майкл michael mikhail аю медведь bear|Миша — как медведь|bear,mount
артур arthur|медведь|bear,crown
даниил данил данила даня данька даниэль daniel danil|суд Божий; его пощадили львы|lion,book
филипп филип philip|любящий коней|horse,castle
оскар oscar|друг оленей|deer,hero
федор фёдор федя теодор матвей мэтью богдан theodore|дар Божий|light,heart
семен семён сёма симон тимофей simon|слышащий Бога|light,dove
елизавета лиза лизавета elizabeth|почитающая Бога|light,lily
давид дэвид david|любимый|crown,heart
шахин шаhин лачын лашын сункар сұңқар сұнқар беркут бүркіт буркит қыран кыран орел орёл сокол ястреб صقر شاهين eagle falcon şahin|орёл, сокол|eagle,mount
карлыгаш қарлығаш карлыгач ласточка swallow|ласточка|bird,home
булбул бұлбұл соловей сандугаш птица құс кус bird|певчая птица|bird,rose
голубь көгершін когершин dove|голубь|dove,heart
лебедь аққу акку swan|лебедь|swan,lily
волк қасқыр каскыр бори бөрі wolf борибек|волк|wolf,mount
конь лошадь ат жылқы тулпар тұлпар аргамак кулын horse|конь|horse,yurt
олень марал газель бұғы deer|олень|deer,mount
овца барашек козы қозы қой lamb рахиль|ягнёнок|lamb,yurt
верблюд түйе туйе бота ботагоз ботагөз camel|верблюжонок|camel,palm
кошка кот мысық мысык кис cat|кошка|cat,home
собака пес ит dog щенок|верный друг|dog,home
сова owl үкі|мудрость|book,moon
гора горы тау جبل mountain казбек эльбрус урал алатау|гора|mount,eagle
сила күш куш power|сила|bear,mount
мечта арман арман dream|мечта|star,bird
удача сәттілік luck тихон тауфик|удача|star,sun
самал ветер жел wind|лёгкий ветер|sea,bird
каспий актау ақтау корабль ship парус|море|sea,gull
ташкент бухара самарканд туркестан туркістан шымкент|древний город|castle,faith
астана крепость қала кала castle|столица, город|castle,crown
карим карима كريم karim|щедрый|garden,palm
амина эмина امينه amina|верная|dove,home
жамиля джамиля جميله jamila|красивая|rose,garden
асель асел әсел assel|сладкая, как мёд|sunflower,garden
самира самир سميره samira|собеседник в вечерней беседе|moon,jasmine
сабина sabina|из племени сабинян|flower,moon
эльвира эльмира|женское имя|flower,win
лето жаз summer подсолнух|лето|sunflower,sun
зима қыс снежана winter|снежная|mount,swan
хлеб нан урожай|достаток|sunflower,home
жазира|остров|sea,palm
азамат azamat|настоящий мужчина|hero,horse
ерасыл асыл|благородный|gem,hero
талгат талғат|красота|sun,mount
мерей мерей|слава, честь|win,sun
томирис tomiris|легендарная царица|crown,horse
шамиль شامل shamil|всеобъемлющий|mount,castle
тахир طاهر tahir|чистый|lily,swan
денис denis|посвящённый Дионису, богу винограда|garden,sunflower
юлия юля ульяна юлиан юлиана julia yulia|из рода Юлиев|flower,sun
григорий гриша grigory|бодрствующий|book,light
глеб gleb|наследник Бога|light,castle
эдуард эдик edward|страж богатства|gem,crown
роберт robert|блистающий славой|win,hero
варвара варя barbara|чужеземка|sea,castle
инна inna|бурный поток|sea,gull
лидия лида lydia|из страны Лидии|gem,flower
таисия тая тася|посвящённая Исиде|moon,flower
эмилия эмиль emil emilia|старательный|win,flower
агата agata|добрая; есть и камень агат|gem,heart
кристина христина christina kristina|христианка|church,light
мурат مراد murat|желание, цель|star,hero
рашид رشيد rashid|идущий верным путём|light,mount
саид саида سعيد said|счастливый|sun,bird
сабир صابر|терпеливый|mount,palm
халид خالد khalid|вечный|mount,hero
динара динар dinara|золотая монета|gem,flower
жанар жанара|сияние глаз|light,star
алла alla|женское имя|flower,garden
`;
/* части имён, когда самого имени в словаре нет: Гүлзада → цветок, Нурбек → свет */
const PIECES = [['арслан|аслан|арыстан|шер$', 'лев', 'lion'], ['гул', 'цветок', 'flower'], ['нур|nur', 'свет', 'light'], ['^ай|ай$|^ay', 'луна', 'moon'], ['^кун|кун$', 'солнце', 'sun'], ['батыр|батр', 'богатырь', 'hero'], ['темир|тимур', 'железо', 'hero'], ['алтын|^зар|алмас', 'золото', 'gem'],
  ['султан|хан$|^хан|шах|бек$|^бек|мырза|мирза|^амир', 'правитель', 'crown'], ['жан$|джан$|^жан|^дил', 'душа', 'heart'], ['дин$|улла|^абд|^абу|ислам', 'вера', 'faith'], ['слав$|слава$', 'слава', 'win'], ['мир$|^мир|мира$', 'мир', 'dove'], ['свет|^яр', 'свет', 'light'], ['^люб|мил', 'милый', 'heart'], ['тау$|^тау', 'гора', 'mount'], ['жулдыз', 'звезда', 'star'], ['сулу', 'красавица', 'flower'], ['берик|болат|булат', 'крепкий, сталь', 'hero'], ['мар[иья]', 'желанная', 'heart']];
/* корни слов: по ним понятен смысл, написанный своими словами, — «храбрый, любит лошадей и море» */
const ROOTS = [['льв[еаицуо]|^лев$', 'lion'], ['роз[аыеуо]', 'rose'], ['тюльпан', 'tulip'], ['лили', 'lily'], ['жасмин', 'jasmine'], ['подсолн', 'sunflower'], ['цвет|цвест|букет', 'flower'], ['милос|добр|щедр|помощ|помог|забот|хлеб|жалост|благот|мейирим|кайыр', 'mercy'], ['молит|намаз|^вер[аыуеи]|верующ|мечет|аллах|дуа', 'faith'], ['кааб|мекк|хадж', 'kaaba'], ['коран', 'quran'], ['оазис|пальм|финик', 'palm'], ['лун[аыоуе]|полумес|^ай$', 'moon'], ['звезд|жулдыз', 'star'], ['солн|^кун$', 'sun'], ['свет|сиян|лампад|свеч|нур', 'light'], ['орел|орл[аыои]|беркут|сокол|кыран|бурк[ие]т', 'eagle'], ['голуб|^мир$|мирн|кептер|бейбит', 'dove'], ['птиц|птич|певч|ласточ|солов|^кус', 'bird'], ['лебед|акку', 'swan'], ['чайк', 'gull'], ['волк|волч|каскыр|бори', 'wolf'], ['кон[ья]$|конн|лошад|скакун|всадн|жеребе|жылкы', 'horse'], ['олен|марал|лань|газел|бугы|киик', 'deer'], ['барашк|баран|овц|овеч|ягнен|пастух|отар|^кой$|козы', 'lamb'], ['медвед|медвеж|^аю', 'bear'], ['верблю|пустын|караван|^туйе', 'camel'], ['кошк|кошек|кошеч|котен|^кот[аыи]?$|мысык', 'cat'], ['собак|собач|щен|верн|друг|друж|^ит$|дос(тык)?$', 'dog'], ['мор[еяю]|моряк|океан|корабл|волн[аыу]|рыбак|плав|тениз', 'sea'], ['жемчуг|жемчуж|меруерт|маржан', 'pearl'], ['алмаз|рубин|изумруд|драгоц|самоцв|сокровищ|алтын|золот', 'gem'], ['^гор[аыеуо]|горн|вершин|скал|высок|тау', 'mount'], ['геро|воин|храбр|смел|отваж|сильн|защит|солдат|батыр|богатыр|стойк', 'hero'], ['корол|царь|царств|царск|хан$|султан|правит|вожд|лидер|корон|власт|патша', 'crown'], ['побед|чемпион|спорт|успе|триумф|жениc|женис', 'win'], ['книг|чита|учи|учен|учит|мудр|умн|знан|школ|наук|писат|врач|студент|билим|кытап|китап', 'book'], ['жизн|живущ|рост|раст[иуе]|посад|природ|дерев|лес[ануо]?$|омир|агаш', 'life'], ['любов|любим|любящ|любл|сердц|сердеч|нежн|жених|невест|свадьб|муж$|жен[аыу]$|махабб|журек', 'heart'], ['мам[аыеуо]|матер|мать|бабуш|ана(шым)?$|аже$', 'mother'], ['пап[аыеуо]$|отец|отц|отцов|дедуш|^ак[ею]|^ата$', 'father'], ['семь|семей|родн|родител|отбасы|жануя', 'family'], ['^дом[аеуо]?$|домашн|очаг|уют|^уй$|гостепр', 'home'], ['юрт|степ[ьин]|кочев|шанырак|дала', 'yurt'], ['церк|христ|храм|ангел|пасх|икон', 'church'], ['^сад[аыуе]?$|садов|садик|урюк|яблон|фрукт', 'garden'], ['крепост|замок|замк|башн|рыцар', 'castle'], ['музык|песн|пою|поет|певе|певиц|домбр|танц|скрип|гитар|ан(ши)?$', 'music'], ['мастер|гонч|кузн|строит|ремес|рукодел|художн|творч|шебер', 'craft'], ['урож|пшен|поле$|колос|егин|фермер|агроном', 'harvest'], ['детств|дет[иеся]|ребен|малыш|игруш|играть|игры|весел|радост|озорн|бала|шалун', 'kid'], ['чай|^шай|гост[ией]|дастархан', 'yurt']].map(([q, t]) => [new RegExp(q), t]);
const byRoots = (words) => [...new Set(words.flatMap(w => w.length < 2 ? [] : ROOTS.filter(([q]) => q.test(w)).map(q => q[1]).slice(0, 2)))].slice(0, 5);
/** смысл своими словами → сюжеты */
export function about(text) { const D = dict(), W = norm(text).split(/\s+/).filter(Boolean); return [...new Set([...byRoots(W), ...W.flatMap(w => D.get(w)?.t.slice(0, 1) || [])])].slice(0, 5); }
const KZ = { қ: 'к', ғ: 'г', ә: 'а', ө: 'о', ұ: 'у', ү: 'у', і: 'и', ң: 'н', һ: 'х', ё: 'е', й: 'й', ў: 'у', ҳ: 'х', ӣ: 'и', ҷ: 'ж' };
export const norm = (s) => (s || '').toLowerCase().replace(/[қғәөұүіңһёўҳӣҷ]/g, c => KZ[c]).replace(/й/g, '\u0001').normalize('NFD').replace(/[\u0300-\u036f\u064b-\u065f\u0670\u0640]/g, '').normalize('NFC').replace(/\u0001/g, 'й').replace(/[أإآٱ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/ı/g, 'i').replace(/[^\p{L}\s]/gu, ' ').trim();
let MAP = null;
const dict = () => { if (!MAP) { MAP = new Map(); for (const l of DICT.trim().split('\n')) { const [w, m, t] = l.replace(/^[*~]/, '').split('|'), v = { m, t: t.split(','), pure: l[0] === '*' }; for (const n of w.split(/\s+/)) { const k = norm(n).replace(/\s/g, ''); if (k && !MAP.has(k)) MAP.set(k, v); } } } return MAP; };
const cap = (s) => s.replace(/(^|\s)(\p{L})/gu, (a, b, c) => b + c.toUpperCase());
/** слово → { word, text: «Арслан — «лев»», topics: [...], known } */
export function meaning(text) {
  const D = dict(), src = (text || '').trim().replace(/\s+/g, ' '), n = norm(src), one = n.replace(/\s/g, ''), show = src.length > 26 ? src.slice(0, 25) + '…' : src;
  if (!one) return { word: '', text: '', topics: [], known: false };
  const whole = D.get(one) || D.get(one.replace(/^ال/, '')); if (whole) return { word: show, text: norm(whole.m) === n ? cap(show) : `${cap(show)} — «${whole.m}»`, topics: whole.t, known: true, pure: whole.pure };
  const hits = []; for (const w of n.split(/\s+/)) { const e = D.get(w) || D.get(w.replace(/^ال/, '')); if (e) hits.push([w, e]); }
  if (hits.length) return { word: show, text: hits.slice(0, 2).map(([w, e]) => norm(e.m) === w ? cap(w) : `${cap(w)} — «${e.m}»`).join(' · '), topics: [...new Set([...hits.map(h => h[1].t[0]), ...hits.flatMap(h => h[1].t)])].slice(0, 4), known: true, pure: hits.some(h => h[1].pure) };
  const p = PIECES.filter(([r]) => new RegExp(r).test(one)).slice(0, 2);
  if (p.length && one.length > 3) return { word: show, text: `${cap(show)} — в имени есть «${p.map(q => q[1]).join('» и «')}»`, topics: [...new Set(p.map(q => q[2]))], known: true };
  const q = byRoots(n.split(/\s+/)); if (q.length) return { word: show, text: cap(show), topics: q, known: true };
  return { word: show, text: `Слова «${show}» в словаре нет. Напишите ниже, что оно значит, — и вырастет сюжет о нём`, topics: [], known: false };
}
/** если смысл неизвестен — сюжеты, которые подходят любому слову */
export const COMMON = ['life', 'family', 'garden', 'home', 'dove', 'heart', 'yurt', 'harvest'];
