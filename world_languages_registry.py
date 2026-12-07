"""world_languages_registry.py — Canonical 101-Language World Registry (100 Living World Languages + MATH).

Covers 26 distinct Unicode writing systems across all 6 inhabited continents:
  - MENA (11): AR, FA, UR, PS, KU, SD, UG, HE, TR, AZ, MT
  - Europe (31): EN, FR, ES, DE, IT, PT, NL, SV, NO, DA, FI, IS, GA, CY, CA, GL, EU, EL,
                 SQ, RO, HU, ET, LV, LT, PL, CS, SK, SL, HR, BS, AF
  - E. Europe / Caucasus / Central Asia (15): RU, UK, BE, BG, SR, MK, KK, KY, TG, MN,
                 UZ, TK, HY, KA, LA
  - East Asia (6): ZH, ZHT, JA, KO, BO, VI
  - South Asia (14): HI, MR, NE, SA, BN, AS, PA, GU, OR, TA, TE, KN, ML, SI, DV (15)
  - SE Asia & Oceania (12): TH, LO, MY, KM, ID, MS, TL, JV, SU, CEB, MI, SM
  - Africa (13): AM, TI, SW, HA, YO, IG, ZU, XH, SO, OM, RW, MG, SN
  - Americas & Constructed (4): HT, QU, GN, EO
  - Technical (1): MATH

Shared by BOTH `polyglot_scan.py` and `universal_vault_organizer.py`.
"""
import re
import unicodedata
from collections import Counter

# Core 14 subset preserved for `--langs CORE14`
CORE14_CODES = {"AR", "EN", "FR", "ES", "DE", "RU", "ZH", "JA", "KO", "HI", "EL", "AM", "BO", "MATH"}

# Compact structured definition:
# (code, name, region, script_family, unique_chars, keywords_space_sep, probe1, probe2, starter)
_RAW_WORLD_LANGS = [
    # ==================== MENA (11) ====================
    ("AR", "Arabic", "MENA", "arabic_script", "",
     "في من على إلى أن التي الذي عن مع هذا هذه اللغة العلم الماء العالم",
     "الماء ضروري لحياة الإنسان والنبات والحيوان على كوكب الأرض.",
     "يعتمد العلم الحديث على الملاحظة الدقيقة والتجربة القابلة للتكرار.",
     "تعتبر اللغة العربية من أقدم اللغات"),
    ("FA", "Persian", "MENA", "arabic_script", "پچژگیک",
     "در از به که با است این برای را یک علمی آب جهان زبان",
     "آب برای زندگی همه موجودات زنده روی سیاره زمین ضروری است.",
     "روش علمی بر پایه مشاهده دقیق و آزمایش تکرارپذیر استوار است.",
     "علم مدرن بر پایه مشاهده دقیق و"),
    ("UR", "Urdu", "MENA", "arabic_script", "ٹڈڑںےہھ",
     "کے کی کو میں سے پر ہے ہیں اور یہ اس ایک پانی سائنس",
     "زمین پر تمام جانداروں کی زندگی کے لیے پانی نہایت ضروری ہے۔",
     "جدید سائنس درست مشاہدے اور تجربات پر مبنی ہوتی ہے۔",
     "جدید سائنس درست مشاہدے اور تجربات پر"),
    ("PS", "Pashto", "MENA", "arabic_script", "ټډړږښګڼۍې",
     "د په کې له ته او دی ده چې دا یو اوبه ساینس ژوند",
     "اوبه د ځمکې پر مخ د ټولو ژوندیو موجوداتو لپاره اړینې دي.",
     "ساینسي میتود پر دقیقې مشاهدې او ازموینې ولاړ دی.",
     "عصري ساینس پر دقیقې مشاهدې او"),
    ("KU", "Kurdish (Sorani)", "MENA", "arabic_script", "پچژڤگڵڕێۆە",
     "لە بۆ بە و کە ئەم ئاو زانست ژیان زەوی هەموو",
     "ئاو بۆ ژیانی هەموو بوونەوەرە زیندووەکانی سەر زەوی پێویستە.",
     "زانستی نوێ لەسەر چاودێری ورد و تاقیکردنەوە بنیات نراوە.",
     "زانستی نوێ لەسەر چاودێری ورد و"),
    ("SD", "Sindhi", "MENA", "arabic_script", "ٻڀٺٽٿڄڃڇڌڏڍڙڦڪڳڱڻ",
     "جي جو جا ۾ تي کان ۽ آهي آهن هڪ پاڻي سائنس",
     "زمين تي سڀني جاندارن جي زندگي لاءِ پاڻي تمام ضروري آهي.",
     "سائنسي طريقو صحيح مشاهدي ۽ تجربن تي ٻڌل هوندو آهي.",
     "جديد سائنس صحيح مشاهدي ۽ تجربن"),
    ("UG", "Uyghur", "MENA", "arabic_script", "ئەۆۈۇېىڭچپژگ",
     "ۋە بۇ بىر ئۈچۈن بىلەن سۇ ئىلىم ھايات يەر شارى",
     "سۇ يەر شارىدىكى بارلىق جانلىقلارنىڭ ھاياتى ئۈچۈن زۆرۈر.",
     "ئىلمىي ئۇسۇل توغرا كۆزىتىش ۋە تەجرىبىگە تايىنىدۇ.",
     "زامانىۋى ئىلىم توغرا كۆزىتىش ۋە"),
    ("HE", "Hebrew", "MENA", "hebrew", "",
     "של את על עם אל כי לא הוא היא מים מדע החיים",
     "מים חיוניים לחייהם של כל היצורים החיים על פני כדור הארץ.",
     "השיטה המדעית מבוססת על תצפית מדויקת וניסויים חוזרים.",
     "המדע המודרני מבוסס על תצפית מדויקת"),
    ("TR", "Turkish", "MENA", "latin", "ğşıİçöü",
     "ve bir bu için ile olarak olan daha çok bilim su yaşam dünya",
     "Su, Dünya gezegenindeki tüm canlıların yaşamı için vazgeçilmez bir kaynaktır.",
     "Bilimsel yöntem dikkatli gözlem ve tekrarlanabilir deneylere dayanır.",
     "Modern bilim dikkatli gözlem ve deneylere"),
    ("AZ", "Azerbaijani", "MENA", "latin", "əğıöüşç",
     "və bir bu üçün ilə olan elm su həyat yer kürəsi",
     "Su Yer kürəsindəki bütün canlıların həyatı üçün zəruri mənbədir.",
     "Elmi metod dəqiq müşahidə və təkrarlanan təcrübələrə əsaslanır.",
     "Müasir elm dəqiq müşahidə və təcrübələrə"),
    ("MT", "Maltese", "MENA", "latin", "ċġħż",
     "ta il li fil u għal minn huwa hija ilma xjenza ħajja",
     "L-ilma huwa essenzjali għall-ħajja tal-ħlejjaq kollha fuq il-pjaneta Dinja.",
     "Il-metodu xjentifiku huwa bbażat fuq osservazzjoni preċiża u esperimenti.",
     "Ix-xjenza moderna hija bbażata fuq osservazzjoni"),

    # ==================== EUROPE (31) ====================
    ("EN", "English", "EUROPE", "latin", "",
     "the is are of and to that for with from this which was have been science water earth",
     "Water is essential for all living organisms on planet Earth.",
     "The scientific method relies on careful observation and reproducible experiments.",
     "The history of modern science began when"),
    ("FR", "French", "EUROPE", "latin", "éèêëàâçùûôîœ",
     "le la les de du des une est sont et dans pour avec sur qui que cette méthode science",
     "L'eau est essentielle à la vie de tous les organismes sur la planète Terre.",
     "La méthode scientifique repose sur l'observation précise et l'expérience.",
     "La science moderne repose sur une méthode"),
    ("ES", "Spanish", "EUROPE", "latin", "ñáéíóúü¿¡",
     "el la los las de del una es son y en para con por que como ciencia observación",
     "El agua es indispensable para la vida de todos los seres vivos en la Tierra.",
     "El método científico se basa en la observación rigurosa y la experimentación.",
     "La ciencia moderna se basa en la observación"),
    ("DE", "German", "EUROPE", "latin", "äöüß",
     "der die das den dem des ein eine ist sind und in zu für mit auf von wissenschaft",
     "Wasser ist für das Leben aller Organismen auf dem Planeten Erde unverzichtbar.",
     "Die wissenschaftliche Methode beruht auf genauer Beobachtung und Experimenten.",
     "Die moderne Wissenschaft beruht auf der Beobachtung"),
    ("IT", "Italian", "EUROPE", "latin", "àèéìòù",
     "il lo la gli le di del della un una è sono e in per con che scienza acqua",
     "L'acqua è essenziale per la vita di tutti gli organismi sul pianeta Terra.",
     "Il metodo scientifico si basa sull'osservazione accurata e sugli esperimenti.",
     "La scienza moderna si basa sull'osservazione"),
    ("PT", "Portuguese", "EUROPE", "latin", "ãõçáéíóúâêô",
     "o a os as de do da um uma é são e em para com por que ciência água",
     "A água é essencial para a vida de todos os seres vivos no planeta Terra.",
     "O método científico baseia-se na observação rigorosa e em experimentos.",
     "A ciência moderna baseia-se na observação"),
    ("NL", "Dutch", "EUROPE", "latin", "ëïé",
     "de het een van en in op voor met dat is zijn tot wetenschap water aarde",
     "Water is essentieel voor het leven van alle organismen op de planeet Aarde.",
     "De wetenschappelijke methode berust op nauwkeurige observatie en experimenten.",
     "De moderne wetenschap berust op nauwkeurige"),
    ("SV", "Swedish", "EUROPE", "latin", "åäö",
     "och att det som en ett på för med till av är i vetenskap vatten jorden",
     "Vatten är nödvändigt för allt liv på planeten Jorden.",
     "Den vetenskapliga metoden bygger på noggrann observation och experiment.",
     "Modern vetenskap bygger på noggrann observation"),
    ("NO", "Norwegian", "EUROPE", "latin", "æøå",
     "og at det som en et på for med til av er i vitenskap vann jorden",
     "Vann er helt nødvendig for alt liv på planeten Jorden.",
     "Den vitenskapelige metoden bygger på nøyaktig observasjon og eksperimenter.",
     "Moderne vitenskap bygger på nøyaktig observasjon"),
    ("DA", "Danish", "EUROPE", "latin", "æøå",
     "og at det som en et på for med til af er i videnskab vand jorden",
     "Vand er afgørende for alt liv på planeten Jorden.",
     "Den videnskabelige metode bygger på præcis observation og eksperimenter.",
     "Moderne videnskab bygger på præcis observation"),
    ("FI", "Finnish", "EUROPE", "latin", "äö",
     "ja on että se ei olla myös voi kuin vesi tiede elämä maapallo",
     "Vesi on välttämätöntä kaikelle elämälle maapallolla.",
     "Tieteellinen menetelmä perustuu tarkkaan havainnointiin ja kokeisiin.",
     "Nykyaikainen tiede perustuu tarkkaan havainnointiin"),
    ("IS", "Icelandic", "EUROPE", "latin", "þðáéíóúýöæ",
     "og að í á til með við fyrir sem er eru vatn vísindi jörð",
     "Vatn er nauðsynlegt fyrir allt líf á plánetunni Jörð.",
     "Vísindaleg aðferð byggir á nákvæmri athugun og tilraunum.",
     "Nútímavísindi byggja á nákvæmri athugun og"),
    ("GA", "Irish", "EUROPE", "latin", "áéíóú",
     "an na agus ar le go i ag tá is uisce eolaíocht saol",
     "Tá uisce riachtanach do bheatha gach orgánaigh ar phláinéad an Domhain.",
     "Braitheann an modh eolaíoch ar bhreathnóireacht chruinn agus ar thurgnaimh.",
     "Braitheann an eolaíocht nua-aimseartha ar"),
    ("CY", "Welsh", "EUROPE", "latin", "ŵŷâêîô",
     "yr yn y ac ar am gan mae bod dŵr gwyddoniaeth bywyd",
     "Mae dŵr yn hanfodol ar gyfer bywyd pob organeb ar y blaned Ddaear.",
     "Mae'r dull gwyddonol yn seiliedig ar arsylwi manwl ac arbrofion.",
     "Mae gwyddoniaeth fodern yn seiliedig ar"),
    ("CA", "Catalan", "EUROPE", "latin", "çàèéíòóúïü·",
     "el la els les de del un una és són i en per amb que ciència aigua",
     "L'aigua és essencial per a la vida de tots els organismes del planeta Terra.",
     "El mètode científic es basa en l'observació precisa i l'experimentació.",
     "La ciència moderna es basa en l'observació"),
    ("GL", "Galician", "EUROPE", "latin", "ñáéíóú",
     "o a os as de do da un unha é son e en para con que ciencia auga",
     "A auga é fundamental para a vida de todos os organismos na Terra.",
     "O método científico baséase na observación rigorosa e nos experimentos.",
     "A ciencia moderna baséase na observación"),
    ("EU", "Basque", "EUROPE", "latin", "ñ",
     "eta da dira bat duten baina edo ere ura zientzia bizitza lurra",
     "Ura ezinbestekoa da Lurreko izaki bizidun guztien bizitzarako.",
     "Metodo zientifikoa behaketa zehatzean eta esperimentuetan oinarritzen da.",
     "Zientzia modernoa behaketa zehatzean eta"),
    ("EL", "Greek", "EUROPE", "greek", "",
     "η το τα οι της του των και σε για με από είναι επιστήμη νερό",
     "Το νερό είναι απαραίτητο για τη ζωή όλων των οργανισμών στον πλανήτη Γη.",
     "Η επιστημονική μέθοδος βασίζεται στην παρατήρηση και το πείραμα.",
     "Η σύγχρονη επιστήμη βασίζεται στην παρατήρηση"),
    ("SQ", "Albanian", "EUROPE", "latin", "ëç",
     "dhe në të me për nga është janë një uji shkenca jeta toka",
     "Uji është thelbësor për jetën e të gjitha gjallesave në planetin Tokë.",
     "Metoda shkencore bazohet në vëzhgim të saktë dhe eksperimente.",
     "Shkenca moderne bazohet në vëzhgim të"),
    ("RO", "Romanian", "EUROPE", "latin", "ăâîșț",
     "și în de la cu pe pentru este sunt un o care știință apă viață",
     "Apa este esențială pentru viața tuturor organismelor de pe planeta Pământ.",
     "Metoda științifică se bazează pe observație precisă și experimente.",
     "Știința modernă se bazează pe observație"),
    ("HU", "Hungarian", "EUROPE", "latin", "őűáéíóöúü",
     "a az és hogy nem egy van volt meg csak víz tudomány élet föld",
     "A víz elengedhetetlen a Föld bolygón élő minden élőlény számára.",
     "A tudományos módszer pontos megfigyelésen és kísérleteken alapul.",
     "A modern tudomány pontos megfigyelésen és"),
    ("ET", "Estonian", "EUROPE", "latin", "õäöü",
     "ja on et ei see mis kui aga vesi teadus elu maa",
     "Vesi on eluliselt vajalik kõigile planeedil Maa elavatele organismidele.",
     "Teaduslik meetod põhineb täpsel vaatlusel ja korratavatel katsetel.",
     "Kaasaegne teadus põhineb täpsel vaatlusel"),
    ("LV", "Latvian", "EUROPE", "latin", "āčēģīķļņšūž",
     "un ir ka ar par no uz kas bet ūdens zinātne dzīvība zeme",
     "Ūdens ir būtisks visu dzīvo organismu pastāvēšanai uz planētas Zeme.",
     "Zinātniskā metode balstās uz precīziem novērojumiem un eksperimentiem.",
     "Mūsdienu zinātne balstās uz precīziem novērojumiem"),
    ("LT", "Lithuanian", "EUROPE", "latin", "ąčęėįšųūž",
     "ir kad su į iš per nuo yra buvo vanduo mokslas gyvybė žemė",
     "Vanduo yra būtinas visų gyvų organizmų gyvybei Žemės planetoje.",
     "Mokslinis metodas remiasi tiksliu stebėjimu ir pakartojamais eksperimentais.",
     "Šiuolaikinis mokslas remiasi tiksliu stebėjimu"),
    ("PL", "Polish", "EUROPE", "latin", "ąćęłńóśźż",
     "i w na z do że się jest nie są dla przez woda nauka życie ziemia",
     "Woda jest niezbędna do życia wszystkich organizmów na planecie Ziemia.",
     "Metoda naukowa opiera się na dokładnej obserwacji i eksperymentach.",
     "Współczesna nauka opiera się na dokładnej"),
    ("CS", "Czech", "EUROPE", "latin", "áčďéěíňóřšťúůýž",
     "a v na se je že z do pro s jako voda věda život země",
     "Voda je nezbytná pro život všech organismů na planetě Zemi.",
     "Vědecká metoda je založena na přesném pozorování a experimentech.",
     "Moderní věda je založena na přesném"),
    ("SK", "Slovak", "EUROPE", "latin", "áäčďéíĺľňóôŕšťúýž",
     "a v na sa je že z do pre s ako voda veda život zem",
     "Voda je nevyhnutná pre život všetkých organizmov na planéte Zem.",
     "Vedecká metóda je založená na presnom pozorovaní a experimentoch.",
     "Moderná veda je založená na presnom"),
    ("SL", "Slovenian", "EUROPE", "latin", "čšž",
     "in v na je da se z za ki so voda znanost življenje zemlja",
     "Voda je nujna za življenje vseh organizmov na planetu Zemlja.",
     "Znanstvena metoda temelji na natančnem opazovanju in poskusih.",
     "Sodobna znanost temelji na natančnem opazovanju"),
    ("HR", "Croatian", "EUROPE", "latin", "čćđšž",
     "i u na je da se za s od koji su voda znanost život zemlja",
     "Voda je neophodna za život svih organizama na planetu Zemlji.",
     "Znanstvena metoda temelji se na preciznom promatranju i pokusima.",
     "Suvremena znanost temelji se na preciznom"),
    ("BS", "Bosnian", "EUROPE", "latin", "čćđšž",
     "i u na je da se za sa od koji su voda nauka život zemlja",
     "Voda je neophodna za život svih živih bića na planeti Zemlji.",
     "Naučna metoda se zasniva na preciznom posmatranju i eksperimentima.",
     "Savremena nauka se zasniva na preciznom"),
    ("AF", "Afrikaans", "EUROPE", "latin", "êëîïôû",
     "die en van in is op vir met dat nie wat water wetenskap aarde",
     "Water is noodsaaklik vir die lewe van alle organismes op die planeet Aarde.",
     "Die wetenskaplike metode berus op noukeurige waarneming en eksperimente.",
     "Moderne wetenskap berus op noukeurige waarneming"),

    # ==================== E. EUROPE, CAUCASUS & CENTRAL ASIA (15) ====================
    ("RU", "Russian", "EURASIA", "cyrillic", "ыэъё",
     "и в на не что с по для это как от из вода наука земля",
     "Вода необходима для жизни всех живых организмов на планете Земля.",
     "Научный метод опирается на наблюдение и воспроизводимые эксперименты.",
     "Современная наука опирается на точные наблюдения"),
    ("UK", "Ukrainian", "EURASIA", "cyrillic", "іїєґ",
     "і в на що з до для це як від вода наука життя земля",
     "Вода необхідна для життя всіх живих організмів на планеті Земля.",
     "Науковий метод ґрунтується на точному спостереженні та експериментах.",
     "Сучасна наука ґрунтується на точному спостереженні"),
    ("BE", "Belarusian", "EURASIA", "cyrillic", "ўіё",
     "і ў на што з для гэта як ад вада навука жыццё зямля",
     "Вада неабходная для жыцця ўсіх жывых арганізмаў на планеце Зямля.",
     "Навуковы метад абапіраецца на дакладнае назіранне і эксперыменты.",
     "Сучасная навука абапіраецца на дакладнае"),
    ("BG", "Bulgarian", "EURASIA", "cyrillic", "ъщюя",
     "и в на за да от с по е са че вода наука живот земя",
     "Водата е необходима за живота на всички организми на планетата Земя.",
     "Научният метод се основава на точно наблюдение и експерименти.",
     "Съвременната наука се основава на точно"),
    ("SR", "Serbian (Cyrillic)", "EURASIA", "cyrillic", "ђјљњћџ",
     "и у на је да се за са од који су вода наука живот земља",
     "Вода је неопходна за живот свих живих организама на планети Земљи.",
     "Научни метод се заснива на прецизном посматрању и експериментима.",
     "Савремена наука се заснива на прецизном"),
    ("MK", "Macedonian", "EURASIA", "cyrillic", "ѓѕјљњќџ",
     "и во на за да од со е се дека вода наука живот земја",
     "Водата е неопходна за животот на сите организми на планетата Земја.",
     "Научниот метод се заснова на прецизно набљудување и експерименти.",
     "Современата наука се заснова на прецизно"),
    ("KK", "Kazakh", "EURASIA", "cyrillic", "әғқңөұүһі",
     "және мен үшін бұл бір су ғылым өмір жер ғаламшары",
     "Су Жер ғаламшарындағы барлық тірі ағзалардың өмірі үшін қажет.",
     "Ғылыми әдіс дәл бақылау мен тәжірибелерге негізделеді.",
     "Қазіргі ғылым дәл бақылау мен тәжірибелерге"),
    ("KY", "Kyrgyz", "EURASIA", "cyrillic", "өүң",
     "жана менен үчүн бул бир суу илим жашоо жер планетасы",
     "Суу Жер планетасындагы бардык тирүү организмдердин жашоосу үчүн зарыл.",
     "Илимий ыкма так байкоого жана тажрыйбаларга таянат.",
     "Заманбап илим так байкоого жана"),
    ("TG", "Tajik", "EURASIA", "cyrillic", "ғӣқӯҳҷ",
     "ва дар ба аз барои ин як об илм ҳаёт замин",
     "Об барои ҳаёти ҳамаи мавҷудоти зинда дар сайёраи Замин зарур аст.",
     "Усули илмӣ ба мушоҳидаи дақиқ ва таҷрибаҳо асос ёфтааст.",
     "Илми муосир ба мушоҳидаи дақиқ ва"),
    ("MN", "Mongolian", "EURASIA", "cyrillic", "өү",
     "ба нь бол тул бүх ус шинжлэх ухаан амьдрал дэлхий",
     "Ус нь Дэлхий гарагийн бүх амьд организмын амьдралд зайлшгүй шаардлагатай.",
     "Шинжлэх ухааны арга нь нарийн ажиглалт болон туршилтад тулгуурладаг.",
     "Орчин үеийн шинжлэх ухаан нь нарийн"),
    ("UZ", "Uzbek", "EURASIA", "latin", "ʻ’",
     "va bu bir uchun bilan suv fan hayot yer sayyorasi",
     "Suv Yer sayyorasidagi barcha tirik organizmlar hayoti uchun zarurdir.",
     "Ilmiy usul aniq kuzatish va takrorlanadigan tajribalarga asoslanadi.",
     "Zamonaviy fan aniq kuzatish va tajribalarga"),
    ("TK", "Turkmen", "EURASIA", "latin", "äňöşüýž",
     "we bu bir üçin bilen suw ylym ýaşaýyş ýer planetasy",
     "Suw Ýer planetasyndaky ähli janly organizmleriň ýaşaýşy üçin zerurdyr.",
     "Ylmy usul takyk gözegçilige we tejribelere esaslanýar.",
     "Häzirki zaman ylmy takyk gözegçilige we"),
    ("HY", "Armenian", "EURASIA", "armenian", "",
     "և է են համար մեջ ջուր գիտություն կյանք երկիր",
     "Ջուրը անհրաժեշտ է Երկիր մոլորակի բոլոր կենդանի օրգանիզմների կյանքի համար։",
     "Գիտական մեթոդը հիմնված է ճշգրիտ դիտարկման և փորձերի վրա։",
     "Ժամանակակից գիտությունը հիմնված է ճշգրիտ"),
    ("KA", "Georgian", "EURASIA", "georgian", "",
     "და არის რომ ეს წყალი მეცნიერება სიცოცხლე დედამიწა",
     "წყალი აუცილებელია დედამიწაზე არსებული ყველა ცოცხალი ორგანიზმის სიცოცხლისთვის.",
     "მეცნიერული მეთოდი ეფუძნება ზუსტ დაკვირვებას და ექსპერიმენტებს.",
     "თანამედროვე მეცნიერება ეფუძნება ზუსტ დაკვირვებას"),
    ("LA", "Latin", "EURASIA", "latin", "",
     "et in est ad cum per ex non sed aqua scientia vita terra",
     "Aqua necessaria est ad vitam omnium animantium in terra.",
     "Ratio scientiae observatione diligenti et experimentis nititur.",
     "Scientia moderna observatione diligenti et"),

    # ==================== EAST ASIA (6) ====================
    ("ZH", "Chinese (Simplified)", "EAST_ASIA", "cjk", "们这为国学发验",
     "的 是 在 和 了 与 科学 实验 水 地球 生命",
     "水是地球上所有生命生存所必需的重要自然资源。",
     "科学方法依赖于严谨的观察和可重复的实验证据。",
     "现代科学的发展离不开严谨的实验"),
    ("ZHT", "Chinese (Traditional)", "EAST_ASIA", "cjk", "們這為國學發驗體",
     "的 是 在 和 了 與 科學 實驗 水 地球 生命",
     "水是地球上所有生命生存所必需的重要自然資源。",
     "科學方法依賴於嚴謹的觀察和可重複的實驗證據。",
     "現代科學的發展離不開嚴謹的實驗"),
    ("JA", "Japanese", "EAST_ASIA", "japanese", "",
     "の に は を が と で す る 科学 観察 実験 水 地球",
     "水は地球上のすべての生命にとって必要不可欠な資源です。",
     "科学的な方法は、正確な観察と再現可能な実験に基づいています。",
     "現代の科学は正確な観察と実験に"),
    ("KO", "Korean", "EAST_ASIA", "hangul", "",
     "은 는 이 가 을 를 의 에 과 와 과학 관찰 실험 물 지구",
     "물은 지구상의 모든 생명체에게 반드시 필요한 자원입니다.",
     "과학적 방법은 정확한 관찰과 재현 가능한 실험에 기반합니다.",
     "현대 과학은 정확한 관찰과 실험을 바탕으로"),
    ("BO", "Tibetan", "EAST_ASIA", "tibetan", "",
     "ནི་ དང་ ཀྱི་ ལ་ ཆུ་ ཚན་རིག་ སྲོག་ཆགས",
     "ཆུ་ནི་ས་གཞིའི་སྟེང་གི་སྲོག་ཆགས་ཐམས་ཅད་ཀྱི་འཚོ་བར་མེད་དུ་མི་རུང་བ་ཞིག་ཡིན།",
     "ཚན་རིག་གི་ཐབས་ལམ་ནི་བརྟག་དཔྱད་དང་ཚོད་ལྟ་ལ་བརྟེན་ནས་གྲུབ་པ་ཡིན།",
     "དེང་རབས་ཚན་རིག་ནི་བརྟག་དཔྱད་དང་"),
    ("VI", "Vietnamese", "EAST_ASIA", "latin", "ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ",
     "của và là trong các một cho với không được nước khoa học trái đất",
     "Nước rất cần thiết cho sự sống của mọi sinh vật trên hành tinh Trái Đất.",
     "Phương pháp khoa học dựa trên sự quan sát chính xác và thực nghiệm.",
     "Khoa học hiện đại dựa trên sự quan sát"),

    # ==================== SOUTH ASIA (15) ====================
    ("HI", "Hindi", "SOUTH_ASIA", "devanagari", "",
     "के का की में है हैं और से को पर लिए जल विज्ञान पृथ्वी",
     "पृथ्वी पर सभी जीवित प्राणियों के जीवन के लिए जल आवश्यक है।",
     "वैज्ञानिक पद्धति सटीक अवलोकन और प्रयोगों पर आधारित होती है।",
     "आधुनिक विज्ञान सटीक अवलोकन और प्रयोग पर"),
    ("MR", "Marathi", "SOUTH_ASIA", "devanagari", "ळ",
     "आणि आहे आहेत साठी मध्ये वर या च्या पाणी विज्ञान जीवन पृथ्वी",
     "पृथ्वीवरील सर्व सजीवांच्या जीवनासाठी पाणी अत्यंत आवश्यक आहे.",
     "वैज्ञानिक पद्धत अचूक निरीक्षण आणि प्रयोगांवर आधारित असते.",
     "आधुनिक विज्ञान अचूक निरीक्षण आणि प्रयोगांवर"),
    ("NE", "Nepali", "SOUTH_ASIA", "devanagari", "",
     "र छ छन् को का की मा ले लागि पानी विज्ञान जीवन पृथ्वी",
     "पृथ्वीका सबै जीवित प्राणीहरूको जीवनका लागि पानी अत्यन्त आवश्यक छ।",
     "वैज्ञानिक विधि सटीक अवलोकन र प्रयोगहरूमा आधारित हुन्छ।",
     "आधुनिक विज्ञान सटीक अवलोकन र प्रयोगहरूमा"),
    ("SA", "Sanskrit", "SOUTH_ASIA", "devanagari", "ः",
     "च अस्ति सन्ति कृते सर्वेषां जलम् विज्ञानम् जीवनम् पृथिव्याम्",
     "पृथिव्यां सर्वेषां जीवानां जीवनाय जलम् अत्यन्तम् आवश्यकम् अस्ति।",
     "वैज्ञानिकपद्धतिः सूक्ष्मनिरीक्षणे प्रयोगेषु च आधारिता भवति।",
     "आधुनिकं विज्ञानं सूक्ष्मनिरीक्षणे प्रयोगेषु"),
    ("BN", "Bengali", "SOUTH_ASIA", "bengali", "",
     "এবং এই যে এর জন্য হয় করে জল পানি বিজ্ঞান জীবন পৃথিবী",
     "পৃথিবীর সকল জীবিত প্রাণীর জীবনের জন্য জল অপরিহার্য।",
     "বৈজ্ঞানিক পদ্ধতি সঠিক পর্যবেক্ষণ এবং পরীক্ষার উপর ভিত্তি করে।",
     "আধুনিক বিজ্ঞান সঠিক পর্যবেক্ষণ এবং পরীক্ষার"),
    ("AS", "Assamese", "SOUTH_ASIA", "bengali", "ৰৱ",
     "আৰু হয় বাবে এই সকলো পানী বিজ্ঞান জীৱন পৃথিৱী",
     "পৃথিৱীৰ সকলো জীৱিত প্ৰাণীৰ জীৱনৰ বাবে পানী অতি প্ৰয়োজনীয়।",
     "বৈজ্ঞানিক পদ্ধতি সঠিক পৰ্যবেক্ষণ আৰু পৰীক্ষাৰ ওপৰত আধাৰিত।",
     "আধুনিক বিজ্ঞান সঠিক পৰ্যবেক্ষণ আৰু"),
    ("PA", "Punjabi (Gurmukhi)", "SOUTH_ASIA", "gurmukhi", "",
     "ਅਤੇ ਹੈ ਹਨ ਲਈ ਵਿੱਚ ਦੇ ਦੀ ਦਾ ਪਾਣੀ ਵਿਗਿਆਨ ਜੀਵਨ ਧਰਤੀ",
     "ਧਰਤੀ ਉੱਤੇ ਸਾਰੇ ਜੀਵਾਂ ਦੇ ਜੀਵਨ ਲਈ ਪਾਣੀ ਬਹੁਤ ਜ਼ਰੂਰੀ ਹੈ।",
     "ਵਿਗਿਆਨਕ ਵਿਧੀ ਸਹੀ ਨਿਰੀਖਣ ਅਤੇ ਪ੍ਰਯੋਗਾਂ ਉੱਤੇ ਆਧਾਰਿਤ ਹੁੰਦੀ ਹੈ।",
     "ਆਧੁਨਿਕ ਵਿਗਿਆਨ ਸਹੀ ਨਿਰੀਖਣ ਅਤੇ"),
    ("GU", "Gujarati", "SOUTH_ASIA", "gujarati", "",
     "અને છે માટે માં ના ની નું પાણી વિજ્ઞાન જીવન પૃથ્વી",
     "પૃથ્વી પરના તમામ જીવોના જીવન માટે પાણી અત્યંત જરૂરી છે.",
     "વૈજ્ઞાનિક પદ્ધતિ ચોક્કસ અવલોકન અને પ્રયોગો પર આધારિત હોય છે.",
     "આધુનિક વિજ્ઞાન ચોક્કસ અવલોકન અને"),
    ("OR", "Odia", "SOUTH_ASIA", "odia", "",
     "ଏବଂ ଅଟେ ପାଇଁ ରେ ର ସମସ୍ତ ଜଳ ବିଜ୍ଞାନ ଜୀବନ ପୃଥିବୀ",
     "ପୃଥିବୀର ସମସ୍ତ ଜୀବଜନ୍ତୁଙ୍କ ଜୀବନ ପାଇଁ ଜଳ ଅତ୍ୟନ୍ତ ଆବଶ୍ୟକ।",
     "ବୈଜ୍ଞାନିକ ପଦ୍ଧତି ସଠିକ୍ ପର୍ଯ୍ୟବେକ୍ଷଣ ଏବଂ ପରୀକ୍ଷଣ ଉପରେ ଆଧାରିତ।",
     "ଆଧୁନିକ ବିଜ୍ଞାନ ସଠିକ୍ ପର୍ଯ୍ୟବେକ୍ଷଣ ଏବଂ"),
    ("TA", "Tamil", "SOUTH_ASIA", "tamil", "",
     "மற்றும் ஒரு இந்த அந்த நீர் அறிவியல் வாழ்க்கை பூமி",
     "பூமியில் வாழும் அனைத்து உயிரினங்களுக்கும் நீர் மிகவும் அவசியம்.",
     "அறிவியல் முறை துல்லியமான கவனிப்பு மற்றும் சோதனைகளை அடிப்படையாகக் கொண்டது.",
     "நவீன அறிவியல் துல்லியமான கவனிப்பு மற்றும்"),
    ("TE", "Telugu", "SOUTH_ASIA", "telugu", "",
     "మరియు ఒక ఈ ఆ నీరు విజ్ఞానం జీవితం భూమి",
     "భూమిపై నివసించే అన్ని జీవుల జీవితానికి నీరు చాలా అవసరం.",
     "శాస్త్రీయ పద్ధతి ఖచ్చితమైన పరిశీలన మరియు ప్రయోగాలపై ఆధారపడి ఉంటుంది.",
     "ఆధునిక విజ్ఞానం ఖచ్చితమైన పరిశీలన మరియు"),
    ("KN", "Kannada", "SOUTH_ASIA", "kannada", "",
     "ಮತ್ತು ಒಂದು ಈ ಆ ನೀರು ವಿಜ್ಞಾನ ಜೀವನ ಭೂಮಿ",
     "ಭೂಮಿಯ ಮೇಲಿನ ಎಲ್ಲಾ ಜೀವಿಗಳ ಬದುಕಿಗೆ ನೀರು ಅತ್ಯಗತ್ಯವಾಗಿದೆ.",
     "ವೈಜ್ಞಾನಿಕ ವಿಧಾನವು ನಿಖರವಾದ ವೀಕ್ಷಣೆ ಮತ್ತು ಪ್ರಯೋಗಗಳನ್ನು ಆಧರಿಸಿದೆ.",
     "ಆಧುನಿಕ ವಿಜ್ಞಾನವು ನಿಖರವಾದ ವೀಕ್ಷಣೆ ಮತ್ತು"),
    ("ML", "Malayalam", "SOUTH_ASIA", "malayalam", "",
     "ഒരു ഈ ആ ഉം ജലം ശാസ്ത്രം ജീവിതം ഭൂമി",
     "ഭൂമിയിലെ എല്ലാ ജീവജാലങ്ങളുടെയും നിലനിൽപ്പിന് ജലം അത്യന്താപേക്ഷിതമാണ്.",
     "ശാസ്ത്രീയ രീതി കൃത്യമായ നിരീക്ഷണത്തെയും പരീക്ഷണങ്ങളെയും അടിസ്ഥാനമാക്കിയുള്ളതാണ്.",
     "ആധുനിക ശാസ്ത്രം കൃത്യമായ നിരീക്ഷണത്തെയും"),
    ("SI", "Sinhala", "SOUTH_ASIA", "sinhala", "",
     "සහ හා සඳහා මත වන ජලය විද්‍යාව ජීවිතය පෘථිවිය",
     "පෘථිවියේ සියලුම ජීවීන්ගේ පැවැත්ම සඳහා ජලය අත්‍යවශ්‍ය වේ.",
     "විද්‍යාත්මක ක්‍රමය නිවැරදි නිරීක්ෂණය සහ පරීක්ෂණ මත පදනම් වේ.",
     "නවීන විද්‍යාව නිවැරදි නිරීක්ෂණය සහ"),
    ("DV", "Dhivehi (Thaana)", "SOUTH_ASIA", "thaana", "",
     "އަދި އަށް ގައި އަކީ ފެން ސައިންސް ދިރިއުޅުން",
     "ދުނިޔޭގައި ދިރިއުޅޭ ހުރިހާ ދިރޭތަކެއްޗަށް ފެން ވަރަށް މުހިންމެވެ.",
     "ސައިންޓިފިކް ގޮތަކީ ރަނގަޅު ބެލުންތަކާއި ތަޖުރިބާގެ މައްޗަށް ބިނާވާ ގޮތެކެވެ.",
     "ޒަމާނީ ސައިންސް ބިނާވެފައިވަނީ ރަނގަޅު"),

    # ==================== SE ASIA & OCEANIA (12) ====================
    ("TH", "Thai", "SE_ASIA", "thai", "",
     "และ ใน ของ ที่ เป็น น้ำ วิทยาศาสตร์ ชีวิต โลก",
     "น้ำเป็นทรัพยากรที่จำเป็นอย่างยิ่งต่อการดำรงชีวิตของสิ่งมีชีวิตทุกชนิดบนโลก",
     "วิธีการทางวิทยาศาสตร์อาศัยการสังเกตอย่างรอบคอบและการทดลองที่ทำซ้ำได้",
     "วิทยาศาสตร์สมัยใหม่อาศัยการสังเกตอย่างรอบคอบ"),
    ("LO", "Lao", "SE_ASIA", "lao", "",
     "ແລະ ໃນ ຂອງ ທີ່ ເປັນ ນ້ຳ ວິທະຍາສາດ ຊີວິດ ໂລກ",
     "ນ້ຳເປັນສິ່ງຈຳເປັນຢ່າງຍິ່ງຕໍ່ຊີວິດຂອງສິ່ງມີຊີວິດທັງໝົດໃນໂລກ.",
     "ວິທີການທາງວິທະຍາສາດອີງໃສ່ການສັງເກດທີ່ຖືກຕ້ອງແລະການທົດລອງ.",
     "ວິທະຍາສາດສະໄໝໃໝ່ອີງໃສ່ການສັງເກດ"),
    ("MY", "Burmese (Myanmar)", "SE_ASIA", "myanmar", "",
     "နှင့် သည် တွင် အတွက် ရေ သိပ္ပံ အသက် ကမ္ဘာ",
     "ရေသည် ကမ္ဘာပေါ်ရှိ သက်ရှိအားလုံး၏ အသက်ရှင်သန်ရေးအတွက် မရှိမဖြစ် လိုအပ်ပါသည်။",
     "သိပ္ပံနည်းကျ နည်းလမ်းသည် တိကျသော လေ့လာမှုနှင့် စမ်းသပ်မှုများအပေါ် အခြေခံသည်။",
     "ခေတ်သစ်သိပ္ပံပညာသည် တိကျသော လေ့လာမှု"),
    ("KM", "Khmer", "SE_ASIA", "khmer", "",
     "និង ក្នុង នៃ ដែល សម្រាប់ ទឹក វិទ្យាសាស្ត្រ ជីវិត ផែនដី",
     "ទឹកមានសារៈសំខាន់ខ្លាំងណាស់សម្រាប់ជីវិតរបស់សារពាង្គកាយទាំងអស់នៅលើផែនដី។",
     "វិធីសាស្ត្រវិទ្យាសាស្ត្រពឹងផ្អែកលើការសង្កេតយ៉ាងម៉ត់ចត់និងការពិសោធន៍។",
     "វិទ្យាសាស្ត្រទំនើបពឹងផ្អែកលើការសង្កេត"),
    ("ID", "Indonesian", "SE_ASIA", "latin", "",
     "dan yang di untuk dengan dari pada adalah dalam air ilmu pengetahuan bumi",
     "Air sangat penting bagi kehidupan semua makhluk hidup di planet Bumi.",
     "Metode ilmiah bergantung pada pengamatan yang cermat dan eksperimen.",
     "Ilmu pengetahuan modern bergantung pada pengamatan"),
    ("MS", "Malay", "SE_ASIA", "latin", "",
     "dan yang di untuk dengan daripada kepada ialah dalam air sains bumi",
     "Air amat penting bagi kehidupan semua hidupan di planet Bumi.",
     "Kaedah saintifik bergantung kepada pemerhatian yang teliti dan eksperimen.",
     "Sains moden bergantung kepada pemerhatian"),
    ("TL", "Tagalog / Filipino", "SE_ASIA", "latin", "",
     "ang ng sa at na mga ay para ito tubig agham buhay mundo",
     "Ang tubig ay napakahalaga para sa buhay ng lahat ng nilalang sa mundo.",
     "Ang pamamaraang siyentipiko ay nakabatay sa maingat na pagmamasid at eksperimento.",
     "Ang makabagong agham ay nakabatay sa"),
    ("JV", "Javanese", "SE_ASIA", "latin", "",
     "lan ing kang sing iku ana karo saka banyu ilmu urip bumi",
     "Banyu iku wigati banget tumrap uripe kabeh makhluk urip ing bumi.",
     "Cara ilmiah adhedhasar pengamatan sing tliti lan eksperimen.",
     "Ilmu pengetahuan modern adhedhasar pengamatan"),
    ("SU", "Sundanese", "SE_ASIA", "latin", "",
     "jeung anu di pikeun ku tina nyaeta cai elmu hirup bumi",
     "Cai kacida pentingna pikeun kahirupan sakumna mahluk hirup di bumi.",
     "Metode ilmiah dumasar kana panalungtikan anu taliti jeung percobaan.",
     "Elmu pangaweruh modern dumasar kana"),
    ("CEB", "Cebuano", "SE_ASIA", "latin", "",
     "ang ug sa nga mga kini alang tubig siyensya kinabuhi kalibutan",
     "Ang tubig hinungdanon kaayo alang sa kinabuhi sa tanang binuhat sa kalibutan.",
     "Ang siyentipikanhong pamaagi gibase sa mabinantayon nga pagpaniid ug eksperimento.",
     "Ang modernong siyensya gibase sa mabinantayon"),
    ("MI", "Maori", "OCEANIA", "latin", "āēīōū",
     "te ngā me ki i o a hei wai pūtaiao ora ao",
     "He mea nui te wai mō te oranga o ngā mea ora katoa i te ao.",
     "E ahu mai ana te tikanga pūtaiao i te mātakitaki me te whakamātau.",
     "E ahu mai ana te pūtaiao hou i te"),
    ("SM", "Samoan", "OCEANIA", "latin", "āēīōūʻ",
     "o le i ma e a ua mo vai faasaienisi ola lalolagi",
     "E tāua tele le vai mo le ola o mea ola uma i luga o le lalolagi.",
     "O le auala faasaienisi e faavae i luga o le matauina ma suesuega.",
     "O le faasaienisi faaonaponei e faavae i"),

    # ==================== AFRICA (13) ====================
    ("AM", "Amharic", "AFRICA", "ethiopic", "",
     "እና ነው ናቸው ላይ ውስጥ ለ ውሃ ሳይንስ ሕይወት ምድር",
     "ውሃ በምድር ላይ ላሉ ሕያዋን ፍጥረታት ሁሉ እጅግ አስፈላጊ ነው።",
     "ሳይንሳዊ ዘዴ በትክክለኛ ምልከታ እና ሙከራ ላይ የተመሰረተ ነው።",
     "ዘመናዊ ሳይንስ በምልከታ እና በሙከራ ላይ"),
    ("TI", "Tigrinya", "AFRICA", "ethiopic", "",
     "እዩ እዮም ኣብ ናይ ምስ ከም ማይ ሳይንስ ህይወት ምድሪ",
     "ማይ ንህይወት ኩሎም ኣብ ምድሪ ዘለዉ ህያዋን ፍጥረታት ኣዝዩ ኣገዳሲ እዩ።",
     "ሳይንሳዊ ኣገባብ ኣብ ትኽክለኛ ምዕዛብን ፈተነን ዝተመስረተ እዩ።",
     "ዘመናዊ ሳይንስ ኣብ ትኽክለኛ ምዕዛብን"),
    ("SW", "Swahili", "AFRICA", "latin", "",
     "na ya wa katika kwa ni kuwa juu maji sayansi maisha dunia",
     "Maji ni muhimu sana kwa maisha ya viumbe vyote hai duniani.",
     "Njia ya kisayansi inategemea uchunguzi makini na majaribio.",
     "Sayansi ya kisasa inategemea uchunguzi makini"),
    ("HA", "Hausa", "AFRICA", "latin", "ɓɗƙƴ",
     "da na ta a cikin don ya ke su ruwa kimiyya rayuwa duniya",
     "Ruwa yana da matukar muhimmanci ga rayuwar dukkan halittu a duniya.",
     "Hanyar kimiyya ta dogara ne akan lura mai kyau da gwaje-gwaje.",
     "Kimiyyar zamani ta dogara ne akan"),
    ("YO", "Yoruba", "AFRICA", "latin", "ẹọṣáàéèíìóòúù",
     "ni ti ati fun pelu si omi sayensi aye igbesi",
     "Omi ṣe pataki pupọ fun igbesi aye gbogbo ẹda alãye lori ilẹ aye.",
     "Ọna imọ-jinlẹ da lori akiyesi pipe ati awọn idanwo.",
     "Imọ-jinlẹ ode oni da lori akiyesi"),
    ("IG", "Igbo", "AFRICA", "latin", "ịọụṅ",
     "na nke maka bụ ndị n'ime mmiri sayensị ndụ ụwa",
     "Mmiri dị oke mkpa maka ndụ nke ihe niile dị ndụ n'ụwa.",
     "Usoro sayensị dabeere na nleba anya nke ọma na nnwale.",
     "Sayensị nke oge a dabeere na"),
    ("ZU", "Zulu", "AFRICA", "latin", "",
     "futhi ku nge ya wa ngo amanzi isayensi impilo umhlaba",
     "Amanzi abalulekile empilweni yazo zonke izinto eziphilayo emhlabeni.",
     "Indlela yesayensi incike ekuboneni ngokucophelela nasekuhloleni.",
     "Isayensi yesimanje incike ekuboneni ngokucophelela"),
    ("XH", "Xhosa", "AFRICA", "latin", "",
     "kwaye ku nge ya wa ngo amanzi isayensi ubomi umhlaba",
     "Amanzi abaluleke kakhulu ebomini bazo zonke izidalwa eziphilayo emhlabeni.",
     "Indlela yenzululwazi ixhomekeke kuqwalaselo oluchanekileyo novavanyo.",
     "Inzululwazi yale mihla ixhomekeke kuqwalaselo"),
    ("SO", "Somali", "AFRICA", "latin", "",
     "iyo ee ku ka la ah u biyo saynis nolol dhul",
     "Biyuhu waxay muhiim u yihiin nolosha dhammaan noolaha ku nool dhulka.",
     "Habka saynisku wuxuu ku salaysan yahay indho-indhayn sax ah iyo tijaabooyin.",
     "Sayniska casriga ahi wuxuu ku salaysan"),
    ("OM", "Oromo", "AFRICA", "latin", "",
     "fi kan irra keessa nama bishaan saayinsii jireenya lafa",
     "Bishaan jireenya lubbu qabeeyyii lafa irra jiraatan hundaaf baay'ee barbaachisaa dha.",
     "Malli saayinsii ilaalcha sirrii fi yaalii irratti hundaa'a.",
     "Saayinsiin ammayyaa ilaalcha sirrii fi"),
    ("RW", "Kinyarwanda", "AFRICA", "latin", "",
     "na mu ku ya wa kuri amazi siyansi ubuzima isi",
     "Amazi ni ingenzi cyane ku buzima bw'ibinyabuzima byose ku isi.",
     "Uburyo bwa siyansi bushingiye ku kwitegereza neza n'ubushakashatsi.",
     "Siyansi igezweho ishingiye ku kwitegereza"),
    ("MG", "Malagasy", "AFRICA", "latin", "",
     "sy ny amin'ny ho an'ny dia ao rano siansa fiainana tany",
     "Tena ilaina ny rano amin'ny fiainan'ny zavamananaina rehetra eto an-tany.",
     "Ny fomba ara-tsiansa dia mifototra amin'ny fandinihana sy ny fanandramana.",
     "Ny siansa maoderina dia mifototra amin'ny"),
    ("SN", "Shona", "AFRICA", "latin", "",
     "uye mu pa ku zve ne mvura sainzi hupenyu pasi",
     "Mvura yakakosha zvikuru kuhupenyu hwezvisikwa zvose zvipenyu panyika.",
     "Nzira yesainzi yakavakirwa pakuongorora kwakaringana nekuedza.",
     "Sainzi yemazuva ano yakavakirwa pakuongorora"),

    # ==================== AMERICAS & CONSTRUCTED (4) ====================
    ("HT", "Haitian Creole", "AMERICAS", "latin", "èò",
     "ak nan pou ki se yon la yo dlo syans lavi latè",
     "Dlo esansyèl pou lavi tout bèt ak plant k ap viv sou latè.",
     "Metòd syantifik la baze sou obsèvasyon egzak ak eksperyans.",
     "Syans modèn nan baze sou obsèvasyon"),
    ("QU", "Quechua", "AMERICAS", "latin", "ñ",
     "chay kay pachapi llapa yaku yachay kawsay runa",
     "Yakuqa ancha allinmi llapa kawsaqkunapaq kay pachapi.",
     "Yachay ñanqa allin qhawaypi qillqaypi ima sayarin.",
     "Kunan pacha yachayqa allin qhawaypi"),
    ("GN", "Guarani", "AMERICAS", "latin", "ãẽĩõũỹĝñ",
     "ha pe rehe umi peteĩ y tembikuaa tekove yvy",
     "Y iñimportanteterei opaite tekove oikovéva ko yvy ape ári.",
     "Tembikuaa rape oñemopyenda jehecha porã ha jehechakuaa rehe.",
     "Tembikuaa pyahu oñemopyenda jehecha porã"),
    ("EO", "Esperanto", "AMERICAS", "latin", "ĉĝĥĵŝŭ",
     "la kaj de en al por kun per estas akvo scienco vivo tero",
     "Akvo estas esenca por la vivo de ĉiuj organismoj sur la planedo Tero.",
     "La scienca metodo baziĝas sur preciza observado kaj eksperimentoj.",
     "Moderna scienco baziĝas sur preciza observado"),

    # ==================== TECHNICAL / MATH (1) ====================
    ("MATH", "Math/Symbols", "TECHNICAL", "math", "",
     "solve calculate equation sum integral matrix derivative",
     "If 2x + 6 = 14, then 2x = 8 and therefore x = 4.",
     "The square root of 144 is 12, and (12 * 5) + 18 = 78.",
     "Solve step by step: 3x + 9 = 24, so 3x ="),
]


WORLD_LANG_REGISTRY = [
    {
        "code": code,
        "name": name,
        "region": region,
        "script": script,
        "unique_chars": set(uchars),
        "keywords": set(kw.lower().split()),
        "probes": [p1, p2],
        "open_starters": [st],
    }
    for (code, name, region, script, uchars, kw, p1, p2, st) in _RAW_WORLD_LANGS
]

BY_CODE = {e["code"]: e for e in WORLD_LANG_REGISTRY}
BY_SCRIPT_FAMILY = {}
for _e in WORLD_LANG_REGISTRY:
    BY_SCRIPT_FAMILY.setdefault(_e["script"], []).append(_e)


def script_char_ratio(text: str, script: str) -> float:
    """Fraction of meaningful characters in `text` matching `script`."""
    chars = [c for c in text if not c.isspace() and c not in ".,!?;:\"'()[]{}—–-_/\\|«»،؛。、！？「」۔।॥"]
    if not chars:
        return 0.0

    ranges = {
        "arabic_script": lambda c: ("\u0600" <= c <= "\u06FF") or ("\u0750" <= c <= "\u077F") or ("\uFB50" <= c <= "\uFDFF") or ("\uFE70" <= c <= "\uFEFF"),
        "hebrew": lambda c: "\u0590" <= c <= "\u05FF",
        "cyrillic": lambda c: ("\u0400" <= c <= "\u052F"),
        "greek": lambda c: ("\u0370" <= c <= "\u03FF") or ("\u1F00" <= c <= "\u1FFF"),
        "armenian": lambda c: "\u0530" <= c <= "\u058F",
        "georgian": lambda c: ("\u10A0" <= c <= "\u10FF") or ("\u1C90" <= c <= "\u1CBF"),
        "hangul": lambda c: ("\uAC00" <= c <= "\uD7AF") or ("\u1100" <= c <= "\u11FF"),
        "tibetan": lambda c: "\u0F00" <= c <= "\u0FFF",
        "devanagari": lambda c: "\u0900" <= c <= "\u097F",
        "bengali": lambda c: "\u0980" <= c <= "\u09FF",
        "gurmukhi": lambda c: "\u0A00" <= c <= "\u0A7F",
        "gujarati": lambda c: "\u0A80" <= c <= "\u0AFF",
        "odia": lambda c: "\u0B00" <= c <= "\u0B7F",
        "tamil": lambda c: "\u0B80" <= c <= "\u0BFF",
        "telugu": lambda c: "\u0C00" <= c <= "\u0C7F",
        "kannada": lambda c: "\u0C80" <= c <= "\u0CFF",
        "malayalam": lambda c: "\u0D00" <= c <= "\u0D7F",
        "sinhala": lambda c: "\u0D80" <= c <= "\u0DFF",
        "thaana": lambda c: "\u0780" <= c <= "\u07BF",
        "thai": lambda c: "\u0E00" <= c <= "\u0E7F",
        "lao": lambda c: "\u0E80" <= c <= "\u0EFF",
        "myanmar": lambda c: "\u1000" <= c <= "\u109F",
        "khmer": lambda c: "\u1780" <= c <= "\u17FF",
        "ethiopic": lambda c: "\u1200" <= c <= "\u137F",
    }

    if script in ranges:
        fn = ranges[script]
        return sum(1 for c in chars if fn(c)) / len(chars)

    if script == "cjk":
        cjk = sum(1 for c in chars if "\u4E00" <= c <= "\u9FFF")
        kana = sum(1 for c in chars if "\u3040" <= c <= "\u30FF")
        if kana >= 2:
            return 0.0
        return cjk / len(chars)

    if script == "japanese":
        kana = sum(1 for c in chars if "\u3040" <= c <= "\u30FF")
        cjk = sum(1 for c in chars if "\u4E00" <= c <= "\u9FFF")
        if kana < 2:
            return 0.0
        return (kana + cjk) / len(chars)

    if script == "latin":
        lat = sum(1 for c in chars if "LATIN" in unicodedata.name(c, ""))
        return lat / len(chars)

    if script == "math":
        math_syms = set("0123456789=+-*/^√π∑≤≥≠×÷().,\\")
        sym_hits = sum(1 for c in text if c in math_syms)
        has_latex = any(tok in text for tok in ("\\times", "\\frac", "\\sqrt", "\\(", "\\[", "\\div", "\\cdot"))
        has_op = has_latex or any(c in "=+-*/^√π∑≤≥≠×÷" for c in text)
        has_digit = any(c.isdigit() for c in text)
        if not (has_op and has_digit):
            return 0.0
        bonus = 6 if has_latex else 0
        return min(1.0, (sym_hits + bonus) / max(1, len(chars)) * 1.4)

    return 0.0


def _score_shared_script(text: str, entry: dict) -> float:
    words = re.findall(r"[^\W\d_]+", text.lower())
    w_hits = sum(1 for w in words if w in entry["keywords"])
    u_hits = sum(1 for ch in text if ch in entry["unique_chars"])
    return w_hits + 1.5 * u_hits


def verify_generated_language(gen_text: str, lang_entry: dict) -> tuple[bool, float, str]:
    """Verify whether `gen_text` (continuation ONLY) genuinely belongs to `lang_entry`
    without UTF-8 corruption, repetition loops, or drifting into another language!
    """
    if not gen_text or len(gen_text.strip()) < 3:
        return False, 0.0, "EMPTY_GENERATION"
    if "\ufffd" in gen_text:
        return False, 0.0, "CORRUPT_UTF8_REPLACEMENT"

    s_clean = re.sub(r"\s+", "", gen_text)
    if len(s_clean) >= 10:
        tris = [s_clean[i : i + 3] for i in range(len(s_clean) - 2)]
        uniq_tri = len(set(tris)) / max(1, len(tris))
        if uniq_tri < 0.30:
            return False, 0.0, f"DEGENERATE_LOOP(uniq3={uniq_tri:.2f})"
        top_ch_frac = Counter(s_clean).most_common(1)[0][1] / len(s_clean)
        if top_ch_frac > 0.45 and lang_entry["code"] != "MATH":
            return False, 0.0, f"CHAR_LOOP(top={top_ch_frac:.2f})"

    code = lang_entry["code"]
    script = lang_entry["script"]
    s_ratio = script_char_ratio(gen_text, script)

    if code == "MATH":
        if s_ratio < 0.35:
            return False, s_ratio, f"NOT_MATH(ratio={s_ratio:.2f})"
        return True, s_ratio, "OK"

    if script == "latin":
        if s_ratio < 0.68:
            return False, s_ratio, f"NON_LATIN_DRIFT(ratio={s_ratio:.2f})"
        # Anti-drift check against English (and top Latin peers)
        my_sc = _score_shared_script(gen_text, lang_entry)
        en_sc = _score_shared_script(gen_text, BY_CODE["EN"])
        if code != "EN" and en_sc >= 2.0 and en_sc > my_sc:
            return False, s_ratio, f"LANG_DRIFT_TO_EN(my={my_sc:.1f}, en={en_sc:.1f})"
        if code == "EN" and my_sc < 1.0:
            return False, s_ratio, "NO_EN_LEXICAL_EVIDENCE"
        # For non-English Latin languages, check against FR/ES/DE drift too if zero own evidence
        if code != "EN" and my_sc < 1.0:
            for peer in ("FR", "ES", "DE"):
                if peer != code and _score_shared_script(gen_text, BY_CODE[peer]) >= 2.0:
                    return False, s_ratio, f"LANG_DRIFT_TO_{peer}"
        return True, s_ratio, "OK"

    if s_ratio < 0.72:
        return False, s_ratio, f"SCRIPT_MISMATCH(ratio={s_ratio:.2f})"

    # Anti-drift check for shared non-Latin scripts (Arabic-script -> AR, Cyrillic -> RU, Devanagari -> HI)
    anchor_map = {"arabic_script": "AR", "cyrillic": "RU", "devanagari": "HI"}
    if script in anchor_map and code != anchor_map[script]:
        anc = BY_CODE[anchor_map[script]]
        my_sc = _score_shared_script(gen_text, lang_entry)
        anc_sc = _score_shared_script(gen_text, anc)
        if anc_sc >= 2.0 and my_sc == 0.0:
            return False, s_ratio, f"LANG_DRIFT_TO_{anc['code']}"

    return True, s_ratio, "OK"


def identify_world_language(text: str) -> str:
    """Classify any natural-language text snippet into one of the 100 world languages (or auto_script_<name>)."""
    # Step 1: Identify dominant Unicode script family
    counts = Counter()
    for ch in text:
        if not ch.isalpha():
            continue
        cp = ord(ch)
        if (0x0600 <= cp <= 0x06FF) or (0x0750 <= cp <= 0x077F):
            counts["arabic_script"] += 1
        elif 0x0590 <= cp <= 0x05FF:
            counts["hebrew"] += 1
        elif 0x0400 <= cp <= 0x052F:
            counts["cyrillic"] += 1
        elif 0x0370 <= cp <= 0x03FF or 0x1F00 <= cp <= 0x1FFF:
            counts["greek"] += 1
        elif 0x0530 <= cp <= 0x058F:
            counts["armenian"] += 1
        elif 0x10A0 <= cp <= 0x10FF:
            counts["georgian"] += 1
        elif 0x3040 <= cp <= 0x30FF:
            counts["japanese"] += 3
        elif 0x4E00 <= cp <= 0x9FFF:
            counts["cjk"] += 1
        elif 0xAC00 <= cp <= 0xD7AF:
            counts["hangul"] += 1
        elif 0x0F00 <= cp <= 0x0FFF:
            counts["tibetan"] += 1
        elif 0x0900 <= cp <= 0x097F:
            counts["devanagari"] += 1
        elif 0x0980 <= cp <= 0x09FF:
            counts["bengali"] += 1
        elif 0x0A00 <= cp <= 0x0A7F:
            counts["gurmukhi"] += 1
        elif 0x0A80 <= cp <= 0x0AFF:
            counts["gujarati"] += 1
        elif 0x0B00 <= cp <= 0x0B7F:
            counts["odia"] += 1
        elif 0x0B80 <= cp <= 0x0BFF:
            counts["tamil"] += 1
        elif 0x0C00 <= cp <= 0x0C7F:
            counts["telugu"] += 1
        elif 0x0C80 <= cp <= 0x0CFF:
            counts["kannada"] += 1
        elif 0x0D00 <= cp <= 0x0D7F:
            counts["malayalam"] += 1
        elif 0x0D80 <= cp <= 0x0DFF:
            counts["sinhala"] += 1
        elif 0x0780 <= cp <= 0x07BF:
            counts["thaana"] += 1
        elif 0x0E00 <= cp <= 0x0E7F:
            counts["thai"] += 1
        elif 0x0E80 <= cp <= 0x0EFF:
            counts["lao"] += 1
        elif 0x1000 <= cp <= 0x109F:
            counts["myanmar"] += 1
        elif 0x1780 <= cp <= 0x17FF:
            counts["khmer"] += 1
        elif 0x1200 <= cp <= 0x137F:
            counts["ethiopic"] += 1
        elif "LATIN" in unicodedata.name(ch, ""):
            counts["latin"] += 1
        else:
            uname = unicodedata.name(ch, "UNKNOWN").split()[0].lower()
            counts[f"auto_script_{uname}"] += 1

    if not counts:
        return "symbols_only"
    top_script, _ = counts.most_common(1)[0]
    if top_script.startswith("auto_script_"):
        return top_script

    cands = BY_SCRIPT_FAMILY.get(top_script, [])
    if len(cands) == 1:
        return re.sub(r"[^a-z0-9]+", "_", cands[0]["name"].lower()).strip("_")

    # Shared script: rank all candidate languages in that script by keyword + unique_char evidence!
    scored = [( _score_shared_script(text, e), e ) for e in cands]
    scored.sort(key=lambda t: t[0], reverse=True)
    if scored and scored[0][0] > 0:
        return re.sub(r"[^a-z0-9]+", "_", scored[0][1]["name"].lower()).strip("_")
    return f"{top_script}_other"
