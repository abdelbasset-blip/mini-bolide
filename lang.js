// Langues : le français est la source. DICT['texte français'] = [arabe, anglais] ; {x} = valeur insérée.
const DICT={
// menu
"Réglages":["الإعدادات","Settings"],"Défi":["التحدي","Daily"],"Scores":["الترتيب","Scores"],"Amis":["الأصدقاء","Friends"],
"Saison de départ":["فصل البداية","Starting season"],
"Printemps":["الربيع","Spring"],"Été":["الصيف","Summer"],"Automne":["الخريف","Autumn"],"Hiver":["الشتاء","Winter"],
"Glisser ← →":["اسحب يمينًا أو يسارًا","Swipe ← →"],"changer de voie":["تغيير المسار","change lane"],
"Glisser ↑ ou toucher":["اسحب للأعلى أو المس","Swipe ↑ or tap"],"sauter":["القفز","jump"],
"Glisser ↓":["اسحب للأسفل","Swipe ↓"],"retomber vite":["النزول بسرعة","drop fast"],
"Clavier":["لوحة المفاتيح","Keyboard"],"flèches, Espace, T = turbo, P = pause":["الأسهم، المسافة، T للسرعة، P للتوقف","arrows, Space, T = turbo, P = pause"],"Toucher l’éclair":["المس البرق","Tap the bolt"],"turbo":["سرعة قصوى","turbo"],"Turbo prêt !":["السرعة القصوى جاهزة!","Turbo ready!"],"Touche l’éclair":["المس زر البرق","Tap the lightning button"],"Raté !":["لم تصبه!","Missed!"],"{b} esquive":["{b} هرب من الضربة","{b} dodged it"],
"Chargement…":["جارٍ التحميل…","Loading…"],"Connexion trop lente…":["الاتصال بطيء جدًا…","Connection too slow…"],
"Jouer":["العب","Play"],"Défi du jour":["تحدي اليوم","Daily challenge"],"La même course pour tous":["نفس السباق للجميع","The same course for everyone"],"Garage":["المرآب","Garage"],"Classement":["الترتيب","Leaderboard"],"Jouer avec des amis":["العب مع أصدقائك","Play with friends"],
"Menu":["القائمة","Menu"],"Langue":["اللغة","Language"],
// garage
"Voiture précédente":["السيارة السابقة","Previous car"],"Voiture suivante":["السيارة التالية","Next car"],"Couleur":["اللون","Colour"],
"Tes tickets :":["تذاكرك:","Your tickets:"],"Choisir et jouer":["اختر والعب","Choose and play"],"Acheter ({c} tickets)":["شراء ({c} تذكرة)","Buy ({c} tickets)"],
"Bleu":["أزرق","Blue"],"Rouge":["أحمر","Red"],"Vert":["أخضر","Green"],"Violet":["بنفسجي","Purple"],"Néon":["نيون","Neon"],"Carbone":["كربون","Carbon"],"Or":["ذهبي","Gold"],
"Traînée":["أثر السيارة","Trail"],"Aucune":["بدون","None"],"Feuilles":["أوراق","Leaves"],"Étoiles":["نجوم","Stars"],"Feu":["نار","Fire"],"Acheter {n} ({c} tickets)":["شراء {n} ({c} تذكرة)","Buy {n} ({c} tickets)"],"{c} tickets":["{c} تذكرة","{c} tickets"],
"Bolide Support":["سيارة الدعم","Support Racer"],"La voiture de service, fiable":["سيارة الخدمة، يمكنك الاعتماد عليها","The reliable service car"],
"Fourgon Réseau":["شاحنة الشبكة","Network Van"],"Le Wi-Fi dure presque deux fois plus":["يدوم الواي فاي ضعف المدة تقريبًا","Wi-Fi lasts almost twice as long"],
"Tank Firewall":["دبابة الحماية","Firewall Tank"],"4 disques au lieu de 3":["4 أقراص بدل 3","4 disks instead of 3"],
"Fusée Fibre":["صاروخ الألياف","Fibre Rocket"],"La fibre optique dure 4 secondes":["تدوم سرعة الألياف 4 ثوانٍ","Fibre boost lasts 4 seconds"],
"Rover Quantique":["المركبة الكمّية","Quantum Rover"],"Chaque ticket compte double":["كل تذكرة تُحسب مرتين","Every ticket counts twice"],
// classement
"Ton pseudo (visible par tous)":["اسمك في اللعبة (يراه الجميع)","Your nickname (visible to everyone)"],"Ton pseudo":["اسمك في اللعبة","Your nickname"],
"ex. AdminPro":["مثال: AdminPro","e.g. AdminPro"],"Envoyer mon record":["أرسل رقمي القياسي","Send my best score"],
"Général":["الترتيب العام","All time"],"Classement du jour":["ترتيب اليوم","Today's leaderboard"],"Ton meilleur score du jour !":["أفضل نتيجة لك اليوم!","Your best score today!"],"Ton meilleur du jour : {b}":["أفضل نتيجة لك اليوم: {b}","Your best today: {b}"],
"Meilleurs scores":["أفضل النتائج","Best scores"],"Aucun score pour le moment. Sois le premier !":["لا توجد نتائج بعد. كن الأول!","No scores yet. Be the first!"],
"Classement injoignable. Ton record : {b}":["تعذّر فتح الترتيب. رقمك القياسي: {b}","Leaderboard unreachable. Your best: {b}"],
"Écris un pseudo.":["اكتب اسمًا.","Enter a nickname."],"Joue une partie d’abord.":["العب جولة أولًا.","Play a game first."],
"Envoi impossible. Vérifie ta connexion, puis réessaie.":["تعذّر الإرسال. تحقّق من الاتصال ثم حاول مجددًا.","Could not send. Check your connection and try again."],
// salon
"Course entre amis":["سباق مع الأصدقاء","Race with friends"],"Créer un salon":["أنشئ غرفة","Create a room"],"Ou entre le code d'un ami":["أو أدخل رمز صديق","Or enter a friend's code"],
"Rejoindre":["انضم","Join"],"Donne ce code à tes amis. La course part quand tout le monde est prêt.":["أعطِ هذا الرمز لأصدقائك. يبدأ السباق عندما يستعد الجميع.","Give this code to your friends. The race starts when everyone is ready."],
"Prêt":["مستعد","Ready"],"Inviter un ami":["ادعُ صديقًا","Invite a friend"],"Lien copié":["نُسخ الرابط","Link copied"],
"Connexion…":["جارٍ الاتصال…","Connecting…"],"Connexion au salon…":["جارٍ دخول الغرفة…","Joining the room…"],"Reconnexion…":["جارٍ إعادة الاتصال…","Reconnecting…"],
"Mode en ligne indisponible pour le moment. Vérifie ta connexion.":["اللعب عبر الإنترنت غير متاح الآن. تحقّق من الاتصال.","Online mode is unavailable right now. Check your connection."],
"Écris ton pseudo d’abord.":["اكتب اسمك أولًا.","Enter your nickname first."],"Connexion impossible. Vérifie Internet, puis réessaie.":["تعذّر الاتصال. تحقّق من الإنترنت ثم حاول مجددًا.","Could not connect. Check your internet and try again."],
"Le code contient 4 caractères.":["يتكوّن الرمز من 4 أحرف أو أرقام.","The code has 4 characters."],"En attente des autres…":["في انتظار الآخرين…","Waiting for the others…"],"En attente d’un ami…":["في انتظار صديق…","Waiting for a friend…"],
"prêt":["مستعد","ready"],"en course":["في السباق","racing"],"attend":["ينتظر","waiting"],"Salon ouvert {k} · joueurs : {n}":["غرفة مفتوحة {k} · اللاعبون: {n}","Open room {k} · players: {n}"],
"Joueur":["لاعب","Player"],"Viens faire la course ! Code : {c}":["تعال نتسابق! الرمز: {c}","Come and race! Code: {c}"],
// course
"Partez !":["انطلق!","Go!"],"Place":["المركز","Place"],"{d} m":["{d} م","{d} m"],"{t} s":["{t} ث","{t} s"],
"{n} est {d} m devant":["{n} أمامك بـ {d} م","{n} is {d} m ahead"],"{n} est {d} m derrière":["{n} خلفك بـ {d} م","{n} is {d} m behind"],"Tu es seul en course":["أنت وحدك في السباق","You are racing alone"],
"Victoire !":["فزت!","You win!"],"Tu es {p}":["أنت في المركز {p}","You are {p}"],"(toi)":["(أنت)","(you)"],"Revanche":["سباق آخر","Rematch"],"Quitter le salon":["غادر الغرفة","Leave the room"],
"DDoS bloqué":["تم صدّ هجوم DDoS","DDoS blocked"],"DDoS reçu !":["هجوم DDoS عليك!","DDoS hit!"],"de {n}":["من {n}","from {n}"],"DDoS envoyé":["أرسلت هجوم DDoS","DDoS sent"],"Tes adversaires ralentissent":["منافسوك يتباطؤون","Your rivals slow down"],
"Turbo !":["سرعة قصوى!","Turbo!"],"Tu perds du temps":["خسرت بعض الوقت","You lose time"],
// pause et fin
"Pause":["توقف","Pause"],"Pause café":["استراحة قهوة","Coffee break"],"Reprendre":["تابع","Resume"],"Reprendre (la course continue !)":["تابع (السباق مستمر!)","Resume (the race goes on!)"],
"Son : activé":["الصوت: مفعّل","Sound: on"],"Son : coupé":["الصوت: مغلق","Sound: off"],
"Graphismes : auto":["الرسوم: تلقائية","Graphics: auto"],"Graphismes : élevés":["الرسوم: عالية","Graphics: high"],"Graphismes : légers":["الرسوم: خفيفة","Graphics: light"],
"score":["النتيجة","score"],"Score":["النتيجة","Score"],"uptime":["مدة الصمود","uptime"],"tickets":["التذاكر","tickets"],"Rejouer":["العب مجددًا","Play again"],
"Arrivé en {s}":["وصلت إلى {s}","Reached {s}"],"Arrivé en {s}, année {y}":["وصلت إلى {s}، السنة {y}","Reached {s}, year {y}"],
"Nouveau record !":["رقم قياسي جديد!","New best score!"],"Record : {b}":["الرقم القياسي: {b}","Best: {b}"],"Restaurer le backup ({c} tickets)":["استعد النسخة الاحتياطية ({c} تذكرة)","Restore the backup ({c} tickets)"],"Backup restauré":["تمت استعادة النسخة","Backup restored"],
"Grand saut !":["قفزة كبيرة!","Big jump!"],"Prends le tremplin !":["اصعد على المنحدر!","Take the ramp!"],"L’oued est trop large pour sauter":["الوادي أعرض من أن تقفزه","The river is too wide to jump"],"Tombé dans l’oued":["سقطت في الوادي","Fell in the river"],"Erreur critique":["خطأ خطير","Critical error"],"Bourrage papier":["الورق عالق في الطابعة","Paper jam"],"Serveur en panne":["الخادم معطّل","Server down"],"Bloqué par le firewall":["أوقفك جدار الحماية","Blocked by the firewall"],"Poste infecté":["أصابك فيروس","Computer infected"],"Coupure réseau":["انقطعت الشبكة","Network outage"],"Fichiers chiffrés":["تم تشفير ملفاتك","Files encrypted"],
"Dernier disque !":["القرص الأخير!","Last disk!"],"Disque perdu":["خسرت قرصًا","Disk lost"],"Disques restants":["الأقراص المتبقية","Disks left"],
// chocs et classement des courses
"Courses":["السباقات","Races"],"Victoires contre des amis":["عدد مرات الفوز على الأصدقاء","Wins against friends"],"Aucune course pour le moment. Invite un ami !":["لا توجد سباقات بعد. ادعُ صديقًا!","No races yet. Invite a friend!"],
"{n} courses":["السباقات {n}","{n} races"],"Longueur de la course":["طول السباق","Race length"],"Courte":["قصير","Short"],"Normale":["عادي","Normal"],"Longue":["طويل","Long"],
"{w} pts":["{w} نقطة","{w} pts"],"Aspiration":["سحب الهواء","Slipstream"],"km/h":["كم/س","km/h"],"Course : {v} km/h · reprise {a}/5":["السباق: {v} كم/⁠س · تسارع {a}/5","Race: {v} km/h · pickup {a}/5"],"Classement injoignable.":["تعذّر فتح الترتيب.","Can't reach the leaderboard."],
"Choc !":["اصطدام!","Crash!"],"{n} t’a poussé":["{n} دفعك","{n} pushed you"],"Hors piste !":["خرجت عن الطريق!","Off the road!"],
// code de récupération
"Code de récupération":["رمز الاسترجاع","Recovery code"],"Garde ce code. Il te rend tes voitures, tes couleurs, tes tickets et ton record sur un autre téléphone.":["احفظ هذا الرمز. يعيد لك سياراتك وألوانك وتذاكرك وأفضل نتيجة على هاتف آخر.","Keep this code. It brings back your cars, colours, tickets and best score on another phone."],
"Virus à contresens !":["فيروس قادم نحوك!","Oncoming virus!"],"Quitte la voie rouge":["اترك المسار الأحمر","Leave the red lane"],"Apparence":["المظهر","Look"],"Pilote":["السائق","Driver"],"Robot":["روبوت","Robot"],"Technicien":["تقني","Technician"],"Hacker":["هاكر","Hacker"],"Chat":["قط","Cat"],"Moteur":["المحرك","Engine"],"Vitesse max +{n} %":["السرعة القصوى \u2066+{n}%\u2069","Top speed +{n}%"],"Pneus":["العجلات","Tires"],"Change de voie plus vite, glisse moins":["تغيير المسار أسرع وانزلاق أقل","Changes lane faster, slides less"],"Atout":["الميزة الخاصة","Special"],"Turbo prêt avec {n} tickets":["التيربو جاهز بعد {n} تذكرة","Turbo ready with {n} tickets"],"Wi-Fi : {n} secondes":["الواي فاي: {n} ثانية","Wi-Fi: {n} seconds"],"Antivirus au départ, {n} s de protection après un choc":["مضاد فيروسات في البداية، وحماية {n} ث بعد الاصطدام","Antivirus at the start, {n} s of protection after a crash"],"Fibre : {n} secondes":["الألياف الضوئية: {n} ثوانٍ","Fiber: {n} seconds"],"Attire les tickets proches":["تجذب التذاكر القريبة","Pulls in nearby tickets"],"Atelier":["الورشة","Workshop"],"Améliorer":["ترقيات","Upgrades"],"Au maximum":["أعلى مستوى","Maxed out"],"Voiture à acheter":["اشترِ السيارة","Buy the car"],"niveau {l} sur 3":["المستوى {l} من 3","level {l} of 3"],"Voitures":["السيارات","Cars"],"À égalité":["متساوية","Equal"],"Améliorées":["مع الترقيات","Upgraded"],"Montre ton score à tous les joueurs":["أظهر نتيجتك لكل اللاعبين","Show your score to every player"],"Envoyer":["أرسل","Send"],"Réessayer":["أعد المحاولة","Try again"],"Merci !":["شكرا!","Thank you!"],"+2 tickets":["+2 تذاكر","+2 tickets"],"Laisse passer les gens !":["اترك الناس يعبرون!","Let people cross!"],"Laisse traverser {n} passants":["اترك {n} من المارة يعبرون","Let {n} people cross"],"Esquive !":["تفاديته!","Close call!"],"+{g} points":["+{g} نقطة","+{g} points"],"Garde ton garage avec un code":["احفظ مرآبك برمز","Save your garage with a code"],"Créer mon code":["أنشئ رمزي","Create my code"],"Ne le donne à personne : il ouvre ton garage.":["لا تعطه لأحد: إنه يفتح مرآبك.","Don't give it to anyone: it opens your garage."],"Copier le code":["انسخ الرمز","Copy the code"],"Code copié":["تم نسخ الرمز","Code copied"],
"Tu as déjà un code ?":["هل لديك رمز؟","Already have a code?"],"Utiliser":["استعمل","Use"],"Retour":["رجوع","Back"],"Le code contient 12 caractères.":["الرمز من 12 حرفًا أو رقمًا.","The code has 12 characters."],"Ce code est déjà sur cet appareil.":["هذا الرمز موجود على هذا الجهاز.","This code is already on this device."],
"Cet appareil va changer de garage. Note d’abord ton code actuel, puis touche encore « Utiliser ».":["سيتغير المرآب على هذا الجهاز. احفظ رمزك الحالي أولًا، ثم المس «استعمل» مرة أخرى.","This device will switch garage. Save your current code first, then tap “Use” again."],
"Code inconnu. Vérifie les caractères.":["الرمز غير معروف. تأكد من الحروف.","Unknown code. Check the characters."],"Copie impossible. Note le code sur un papier.":["تعذّر النسخ. اكتب الرمز على ورقة.","Can't copy. Write the code down."],
// mondes cachés
"Forêt":["الغابة","Forest"],"Forêt de nuit !":["الغابة في الليل!","Forest at night!"],"Sortie de la forêt":["خرجت من الغابة","Out of the forest"],
"Égypte":["مصر","Egypt"],"Désert d’Égypte !":["صحراء مصر!","Desert of Egypt!"],"Sortie du désert":["خرجت من الصحراء","Out of the desert"],
"Océan":["البحر","Ocean"],"Route de verre !":["طريق الزجاج!","Glass road!"],"Retour sur la terre":["عدت إلى اليابسة","Back on land"],
"Tunnel":["نفق","Tunnel"],"Tunnel secret !":["النفق السري!","Secret tunnel!"],"Plus dur, mais plus riche":["أصعب قليلًا، لكن الجائزة أكبر","Harder, but richer"],"Sortie du tunnel":["خرجت من النفق","Out of the tunnel"],
// partage
"Partager":["شارك نتيجتي","Share"],"Partage impossible":["تعذّرت المشاركة","Could not share"],"Tu peux me battre ?":["هل يمكنك أن تغلبني؟","Can you beat me?"],
"J’ai fait {s} au défi du jour de Mini Bolide. Tu peux me battre ?":["حققت {s} في تحدي اليوم في لعبة Mini Bolide. هل يمكنك أن تغلبني؟","I scored {s} in today's Mini Bolide challenge. Can you beat me?"],
"J’ai fait {s} à Mini Bolide. Tu peux me battre ?":["حققت {s} في لعبة Mini Bolide. هل يمكنك أن تغلبني؟","I scored {s} in Mini Bolide. Can you beat me?"],
"Un ami a fait {s} au défi du jour. À toi !":["حقق صديقك {s} في تحدي اليوم. حان دورك!","A friend scored {s} in today's challenge. Your turn!"],
"Un ami te défie ! La course change chaque jour : voici celle d’aujourd’hui.":["صديقك يتحداك! يتغير السباق كل يوم، وهذا سباق اليوم.","A friend challenges you! The course changes daily: here is today's."],
// en jeu
"Les serveurs bourgeonnent":["الخوادم تُزهر","The servers are in bloom"],"Surchauffe : plus de fibre, plus de vitesse":["حرارة عالية: ألياف أكثر وسرعة أكبر","Overheating: more fibre, more speed"],"Saison des virus : ils bougent !":["موسم الفيروسات: إنها تتحرك!","Virus season: they move!"],"Route gelée : la voiture glisse":["الطريق متجمّد: السيارة تنزلق","Frozen road: the car slides"],
"VLAN 10 · Potager":["VLAN 10 · الحديقة","VLAN 10 · Garden"],"VLAN 20 · Datacenter":["VLAN 20 · مركز البيانات","VLAN 20 · Datacenter"],"VLAN 30 · Bambous":["VLAN 30 · الخيزران","VLAN 30 · Bamboo"],
"ERREUR":["خطأ","ERROR"],"FIREWALL":["جدار حماية","FIREWALL"],
"Fibre optique !":["ألياف ضوئية!","Fibre optic!"],"Antivirus":["مضاد الفيروسات","Antivirus"],"Wi-Fi":["واي فاي","Wi-Fi"],
"Antivirus utilisé":["استعملت مضاد الفيروسات","Antivirus used"],"Antivirus activé":["مضاد الفيروسات يعمل","Antivirus on"],"Encaisse le prochain choc":["يحميك من الصدمة القادمة","Takes the next hit"],"Antivirus offert":["حصلت على مضاد فيروسات","Free antivirus"],
"Wi-Fi renforcé":["واي فاي أقوى","Wi-Fi boosted"],"Les tickets viennent à toi":["التذاكر تأتي إليك","Tickets come to you"],"Backup récupéré":["وجدت نسخة احتياطية","Backup found"],"+1 disque":["قرص إضافي","+1 disk"],
"Patch Tuesday !":["يوم التحديثات!","Patch Tuesday!"],"Pluie de tickets":["مطر من التذاكر","It's raining tickets"],"Système à jour":["النظام محدّث","System up to date"],
"{s} en approche":["{s} يقترب","{s} is coming"],"Traverse le portail":["اعبر البوابة","Go through the portal"],"Bonne année !":["سنة سعيدة!","Happy new year!"],"{s} !":["{s}!","{s}!"],
// première partie
"Glisse sur le côté":["اسحب إلى الجانب","Swipe sideways"],"Glisse vers le haut":["اسحب للأعلى","Swipe up"],"Glisse vers le bas":["اسحب للأسفل","Swipe down"],
"Appuie sur ← ou →":["اضغط على سهم جانبي","Press ← or →"],"Appuie sur ↑":["اضغط على السهم ↑","Press ↑"],"Appuie sur ↓":["اضغط على السهم ↓","Press ↓"],"Bravo !":["أحسنت!","Well done!"],"À toi de jouer":["الآن دورك","Now it's your turn"],
// boss
"Adware":["برنامج الإعلانات","Adware"],"Cheval de Troie":["حصان طروادة","Trojan Horse"],"Phishing":["التصيّد","Phishing"],"Ransomware":["فيروس الفدية","Ransomware"],
"Boss : {b}":["الزعيم: {b}","Boss: {b}"],"Attrape les clés pour le déchiffrer":["اجمع المفاتيح لفك التشفير","Grab the keys to decrypt it"],"{b} s’échappe":["{b} يهرب","{b} escapes"],"Il chiffre {k} tickets":["شفّر {k} من تذاكرك","It encrypts {k} tickets"],
"{b} en colère !":["{b} غاضب!","{b} is angry!"],"MégaSat":["القمر الصناعي العملاق","MegaSat"],"Il lâche des drones-virus ! Attrape les clés":["يرسل طائرات فيروسات! خذ المفاتيح","It drops virus drones! Grab the keys"],"Internet est sauvé !":["أنقذت الإنترنت!","The internet is saved!"],"Bravo, continue !":["أحسنت، واصل!","Well done, keep going!"],"Drone infecté":["طائرة مصابة","Infected drone"],"Vague de virus !":["موجة فيروسات!","Virus wave!"],"Tiens 10 secondes sans choc":["اصمد 10 ثوانٍ دون اصطدام","Hold 10 seconds without a crash"],"Vague passée":["انتهت الموجة","Wave over"],"Vague repoussée !":["نجوت من الموجة!","Wave survived!"],"Ses attaques accélèrent":["هجماته أصبحت أسرع","Its attacks speed up"],"{b} neutralisé !":["هزمت {b}!","{b} defeated!"],"+{g} points, +{k} tickets":["+{g} نقطة، التذاكر +{k}","+{g} points, +{k} tickets"],"Spam":["البريد المزعج","Spam"],
// missions (en arabe, le nombre est déjà dans « 0/{n} »)
"Ticket #{i} : {t} ({a}/{n})":["المهمة {i}: {t} ({a}/{n})","Ticket #{i}: {t} ({a}/{n})"],"Ticket #{i} résolu : +{g} points, +5 tickets":["تمت المهمة {i}: +{g} نقطة، +5 تذاكر","Ticket #{i} solved: +{g} points, +5 tickets"],
"Résous {n} tickets":["اجمع التذاكر","Solve {n} tickets"],"Saute {n} firewalls":["اقفز فوق جدران الحماية","Jump over {n} firewalls"],"Prends {n} fibres optiques":["مرّ فوق الألياف الضوئية","Take {n} fibre pads"],"Passe {n} coupures réseau":["تجاوز انقطاعات الشبكة","Clear {n} network outages"],"Évite {n} pannes matérielles":["تجنّب الأجهزة المعطّلة","Dodge {n} hardware failures"],"Envole-toi sur {n} rampes":["اقفز من المنحدرات","Fly off {n} ramps"],"Échappe à {n} virus":["اهرب من الفيروسات","Escape {n} viruses"]
};
// langue choisie, sinon celle du téléphone, sinon l'anglais
const LANG=(()=>{const ok=['ar','en','fr'];let v='';try{v=localStorage.getItem('mb2_lang');}catch(e){}return ok.includes(v)?v:(navigator.languages||[navigator.language||'']).map(x=>String(x).slice(0,2).toLowerCase()).find(x=>ok.includes(x))||'en';})();
document.documentElement.lang=LANG;document.documentElement.dir=LANG==='ar'?'rtl':'ltr';
function tr(s,v={}){const d=LANG==='fr'?null:DICT[s];return(d?d[LANG==='ar'?0:1]:s).replace(/\{(\w+)\}/g,(m,k)=>k in v?v[k]:m);}
// 1er / 2e, 1st / 2nd, ou simplement le numéro en arabe
function ord(i){const n=i+1;return LANG==='ar'?String(n):LANG==='fr'?(n===1?'1er':n+'e'):n+(['th','st','nd','rd'][n%100>10&&n%100<14?0:n%10]||'th');}
// traduit le HTML écrit en français
function trPage(){const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(w.nextNode()){const n=w.currentNode,k=n.data.trim();if(DICT[k])n.data=n.data.replace(k,()=>tr(k));}
 for(const a of ['aria-label','placeholder'])for(const e of document.querySelectorAll('['+a+']')){const k=e.getAttribute(a);if(DICT[k])e.setAttribute(a,tr(k));}
 for(const b of document.getElementById('langSel').children){b.setAttribute('aria-pressed',b.lang===LANG);b.onclick=()=>{if(b.lang===LANG)return;try{localStorage.setItem('mb2_lang',b.lang);}catch(e){}location.reload();};}}
