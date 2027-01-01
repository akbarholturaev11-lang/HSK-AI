/* HSK AI SHOP sections of the Admin PWA. app.js loads this file when the owner
   opens the Shop and gives it the shell's own tools, so nothing private leaves
   either closure. Shop data stays in memory and goes with reset(). */
(() => {
'use strict';
const words={
  all:'Барчаси',live:'Сайтда',draft:'Қоралама',off:'Олинган',find:'Номидан қидириш',none:'Бундай маҳсулот йўқ.',empty:'Ҳали маҳсулот йўқ.',choose:'Файл танлаш',back:'Орқага',add:'Янги маҳсулот',
  noPrice:'Нархсиз',noPhoto:'Расм йўқ',stale:'Текшириш керак',asks:'Жавоб кутади',tools:'Қўшимча',
  photo:'Расм',addPhoto:'Расм қўшиш',titleTj:'Номи (тожикча)',titleRu:'Номи (русча)',textTj:'Тавсифи (тожикча)',textRu:'Тавсифи (русча)',category:'Бўлим',
  laklakLink:'LakLak ҳаволаси',price:'Нархи, сомони',inStock:'Бор',outOfStock:'Тугаган',unknown:'Номаълум',quantity:'Нечта қолган (ихтиёрий)',availability:'Қолдиқ',
  save:'Сақлаш',saving:'Сақланяпти…',photoBusy:'Расм тайёрланяпти…',saved:'Сақланди',required:'Иккала тилда номини ва бўлимни киритинг.',
  badPrice:'Нархни тўғри киритинг.',badLink:'LakLak ҳаволасини киритинг.',badPhoto:'10 МБ гача JPG, PNG ёки WebP расм танланг.',
  noSale:'Ҳали нарх киритилмаган.',addSale:'LakLak нархини киритиш',laklak:'LakLak',china:'Хитойдан',open:'LakLakʼда очиш',editPrice:'Нарх ва қолдиқ',
  checkedAt:'Текширилган',until:'Амал қилади',expired:'Муддати ўтган',priceNote:'Сақласангиз, ҳозир текширилган деб ёзилади ва 3 кун амал қилади.',
  ready:'Сайтга чиқаришга тайёр.',notReady:'Сайтга чиқариш учун қолди:',publish:'Сайтга чиқариш',unpublish:'Сайтдан олиш',onSite:'Сайтда кўриниб турибди',
  unpublishAsk:'Харидорлар бу маҳсулотни кўрмай қолади. Маълумоти сақланади.',published:'Сайтга чиқди',unpublished:'Сайтдан олинди',seePage:'Сайтда кўриш',
  texts:'Матн ва бўлим',photos:'Расмлар',video:'Видео',variants:'Турлари',stock:'Омбор',codes:'QR кодлар',sources:'Манбалар',tasks:'Агент вазифалари',
  changed:'Маълумот ўзгарган экан, янгиси очилди.',failed:'Сақланмади. Қайта уриниб кўринг.',lost:'Натижа номаълум. Шу тугмани қайта босинг, амал икки марта бажарилмайди.',
  cancelled:'Face ID тасдиқланмади.',loadFailed:'Очилмади.',retry:'Қайта очиш',paused:'Бу иш ҳозир тўхтатилган.',
  approve:'Тасдиқлаш',mine:'Ўзимники',licensed:'Сотувчи рухсат берган',whose:'Расм кимники?',removePhoto:'Расмни олиб ташлаш',removed:'Олиб ташланди',approved:'Тасдиқланди',
  waitingPhoto:'Тасдиқ кутяпти',hiddenPhoto:'Кўринмайди',noPhotos:'Расм йўқ. Расмсиз маҳсулот сайтга чиқмайди.',
  addVideo:'Видео юклаш',noVideo:'Видео йўқ.',videoHint:'MP4, 5–120 сония.',videoWaiting:'Тасдиқ кутяпти',videoLive:'Сайтда',language:'Видео тили',level:'HSK даражаси',removeVideo:'Видеони олиб ташлаш',videoSending:'Видео юкланяпти…',
  pack:'Тўпламда нечта',color:'Ранги',size:'Ўлчами',model:'Модели',edition:'Нашри',barcode:'Штрихкод',addVariant:'Янги тур',onlyVariant:'Битта тур',exists:'Бундай тур бор экан.',variantUnclear:'Аввалги турнинг ранги ёки ўлчами ёзилмаган, шунинг учун янгиси ундан ажралмайди. Алоҳида маҳсулот қилиб қўшинг.',
  ownStock:'Ўз омборимизда',reserved:'Банд',damaged:'Шикастланган',frozen:'Баҳсли',noMoves:'Ҳали ҳаракат йўқ.',count:'Нечта',from:'Қаердан',receive:'Омборга қабул қилиш',unitCost:'Донасининг таннархи',currency:'Валюта',titleDoc:'Харид ҳужжати',custodyDoc:'Омбордаги расми',receivedAt:'Қабул қилинган вақт',confirmStock:'Маҳсулот бизники ва омборда турибди',freeze:'Баҳсли деб ажратиш',freezeLot:'Қайси партия',freezeDoc:'Далил расми',confirmFreeze:'Бу маҳсулот баҳсли, сотилмасин',freezeNeeds:'Партияни ва расмни танланг, белгини қўйинг.',fill:'Маълумот қўшиш',whichProduct:'Қайси маҳсулот',priceIn:'Нархи',basisNote:'Чегирмасиз оддий нархини ёзинг.',cargo:'Юк нархи, сомони',nothingNew:'Камида битта маълумот киритинг.',needDocs:'Иккала файлни, сонини ва таннархини киритинг, белгини қўйинг.',
  newCode:'QR код яратиш',noCodes:'QR код йўқ.',codePaused:'Тўхтатилган',codeActive:'Ишлаяпти',pause:'Тўхтатиш',resume:'Ишга тушириш',copy:'Ҳаволани нусхалаш',copied:'Нусха олинди',printFront:'Олд томони',printBack:'Орқа томони',
  noSources:'Манба йўқ.',watch:'Ўзи текширсин',every12:'12 соатда',every24:'Кунда',never:'Йўқ',checkNow:'Ҳозир текширишга бериш',queued:'Агентга берилди',
  waiting:'Кутяпти',attention:'Хато',finished:'Тугаган',noTasks:'Вазифа йўқ.',untitled:'Янги маҳсулот',next:'Кейингиси',
  intake:'Ҳавола билан маҳсулот бериш',intakeHint:'Ҳаволани беринг, қолганини агент тўлдиради.',intakeLink:'Маҳсулот ҳаволаси',intakeSent:'Агентга берилди',intakeOpen:'Чала маҳсулотлар',missing:'Етишмайди',noIntake:'Чала маҳсулот йўқ.',
  laklakSales:'LakLak савдоси',sales:'Сотилган',returns:'Қайтган',gross:'Савдо',fees:'Комиссия',settled:'Ўтказилган',receivable:'Олишимиз керак',today:'Бугун',week:'Ҳафта',month:'Ой',allTime:'Барчаси',
  // orders
  requests:'Сўровлар',going:'Жараёнда',done:'Тугаган',noOrders:'Бу ерда буюртма йўқ.',letters:'Мижоз хатлари',returnsTitle:'Қайтаришлар',shipments:'Жўнатмалар',pieces:'дона',
  request:'Мижоз сўрови',quote:'Нарх таклифи',goodsCost:'Маҳсулот нархи',freight:'Карго',freightDirect:'Мижоз каргога ўзи тўлайди',serviceFee:'Хизмат ҳақи',total:'Мижоз тўлайди',totalPaid:'Мижоз тўлади',pickup:'Олиб кетиш жойи',
  quoteWaits:'Нарх ҳали тайёр эмас.',quoteWhere:'Нархни ҳозирча дўконнинг ўз панелида тайёрлайсиз.',rateMissing:'Валюта курси ёки карго нархи тасдиқланмаган, шунинг учун жами сумма чиқмади.',customerNotReady:'Нарх тайёр, лекин мижоз шартларни ҳали қабул қилмаган ёки манзили йўқ.',
  sendQuote:'Мижозга юбориш',quoteSent:'Нарх мижозга юборилди',reject:'Рад этиш',rejectAsk:'Сўров ёпилади. Мижоз буни буюртма саҳифасида кўради.',rejectReason:'Сабаби',notFound:'Топилмади',notOurs:'Бундай маҳсулот сотмаймиз',rejected:'Рад этилди',
  withdraw:'Таклифни қайтариб олиш',withdrawAsk:'Мижоз бу нархни қабул қила олмайди. Янги нарх юборишингиз мумкин.',withdrawn:'Таклиф қайтариб олинди',
  buy:'Сотиб олиш',buyLimit:'Кўпи билан',bought:'Сотиб олинган нархи',openSeller:'Сотувчини очиш',validTill:'Муддати',
  recordPurchase:'Харидни ёзиш',supplierOrder:'Сотувчидаги буюртма рақами',paidSum:'Жами тўланган',boughtOn:'Сотиб олинган кун',purchaseProof:'Харид расми ёки чеки',purchaseRecorded:'Харид ёзилди',
  purchaseUnclear:'Харид ўтгани аниқ эмас',purchaseHeld:'Аниқ бўлгунча қайта сотиб олиш ёпиқ',notBought:'Сотиб олинмади',purchaseOpen:'Сотиб олиш яна очиқ',badPurchase:'Рақам, сумма ва расмни киритинг.',
  exact:'Аниқ тури',over:'Келишилгандан қиммат',unused:'Мижозга қайтариладиган фарқ',cancelAsked:'Мижоз бекор қилишни сўради. Сотиб олманг.',
  rate:'Валюта курси',rateNow:'Ҳозирги курс',rateHint:'Банклар жавоб бермаяпти, курсни ўзингиз ёзинг.',rateAuto:'Курс банкдан ўзи янгиланади.',bankAlif:'Алиф',bankDc:'Душанбе Сити',rateOf:'Нечи сомони',rateProof:'Курс кўринган расм',rateSaved:'Курс сақланди',noRate:'Курс киритилмаган.',yuan:'1 юан',dollar:'1 доллар',badRate:'Курс ва расмни киритинг.',
  terms:'Хитой буюртмаси шартлари',termsNone:'Шартларсиз Хитой нархи юборилмайди.',termsMissing:'Аввал шартнома шартларини киритинг.',addTerms:'Шартларни киритиш',newTerms:'Янги шартлар',
  termsLive:'Амал қиляпти',termsOver:'Муддати ўтган',termsEnded:'Тўхтатилган',seller:'Сотувчининг расмий номи',termsTj:'Шартлар (тожикча)',termsRu:'Шартлар (русча)',termsDoc:'Шартлар ҳужжати (кўрик бўлса, хулосаси)',sellerDoc:'Сотувчи ҳужжати',sellerDocIfAny:'Сотувчи ҳужжати (бўлса)',termsUntil:'Қайси кунгача амал қилади',
  collects:'Тўловни ўз ҳисобимга қабул қиламан',carriesFreight:'Карго пулини ҳам мен йиғаман',wereReviewed:'Шартларни олим ва юрист кўриб чиққан',reviewHint:'Белгисиз сақласангиз, «кўрик бўлмаган» деб ёзилади.',review:'Олим ва юрист кўриги',reviewDone:'Бўлган',reviewNone:'Бўлмаган',yes:'Ҳа',no:'Йўқ',badTerms:'Исм, икки матн, шартлар ҳужжати ва муддат керак.',termsSaved:'Шартлар сақланди',
  termsNote:'Қабул қилинмаган нархлар қайта юборилади.',endTerms:'Шартларни тўхтатиш',endTermsAsk:'Хитой нархини юбориш ёпилади. Тўланган буюртмалар давом этади.',termsStopped:'Шартлар тўхтатилди',
  parcels:'Қутилар',trackCode:'Трек рақами',carrier:'Карго',arrived:'Етиб келган',noShipments:'Жўнатма йўқ.',noParcels:'Қути йўқ.',warehouseReady:'Олиб кетишга тайёр',warehouseProof:'Омбор расми',giveBy:'Нима кўрсатиб олади',byPhone:'Телефон',byNamePhone:'Исм ва телефон',
  confirmReady:'Маҳсулот омборда ва олиб кетишга тайёр',handOver:'Мижозга топширилди',handoverProof:'Топшириш расми ёки имзоси',confirmHandover:'Маҳсулотни мижознинг ўзи олди',needProof:'Расмни танланг ва белгини қўйинг.',nothingToDo:'Ҳозир сиздан ҳеч нарса керак эмас.',deliveryElsewhere:'Карго билан етказиш келишуви дўконнинг ўз панелида.',
  noReturns:'Қайтариш йўқ.',where:'Маҳсулот қаерда',proof:'Далил',proofGiven:'Берилган',proofNone:'Йўқ',askProof:'Далил сўраш',asked:'Далил сўралди',reviewed:'Кўриб чиқилди',reviewProof:'Хулоса ҳужжати',confirmReview:'Далилни кўриб чиқдим',refunded:'Қайтарилган пул',afterPurchase:'Хариддан кейин қанча қайтишини шартнома шартлари белгилайди.',
  // money
  payments:'Тўловлар',payment:'Тўлов',noPayments:'Тўлов йўқ.',noPayment:'Мижоз тўлов саҳифасини ҳали очмаган.',due:'Тўлаши керак',came:'Банкда тасдиқланган',short:'Етишмайди',extra:'Ортиқча тушган',account:'Ҳисоб',
  receipts:'Мижоз чеки',noReceipts:'Мижоз ҳали чек юбормаган.',openFile:'Файлни очиш',receiptNew:'Текширилмаган',receiptCounted:'Ҳисобга олинган',receiptRefused:'Рад этилган',noFile:'Файл очилмайди.',
  refuseReceipt:'Чекни рад этиш',refuseReceiptAsk:'Мижоз чекни қайта юборади.',receiptGone:'Чек рад этилди',
  bankSaw:'Пул тушганини ёзиш',bankProof:'Банк кўчирмаси',bankSum:'Тушган сумма, сомони',bankRef:'Банк амали рақами',cameAt:'Тушган вақти (Душанбе)',sawInBank:'Шу ҳисобга тушганини банкда ўзим кўрдим',paySaved:'Тўлов ёзилди',
  badBank:'Кўчирма, сумма, рақам ва вақтни киритинг, белгини қўйинг.',badRef:'Амал рақами лотин ҳарфи ва сонлардан иборат.',bankDiffers:'Бу амал аввал ёзилган ёки вақти мос эмас.',
  wholeSum:'Сумма тўлиқ, харид очилади.',stillShort:'етишмайди. Қолгани келгунча пул мижозники бўлиб туради.',extraBack:'ортиқча, уни мижозга қайтарасиз.',tooLate:'Муддатдан кейин тушган. Харид очилмайди, пул мижозга қайтарилади.',
  moneyBack:'Пул қайтариш',cancelledOrder:'Бекор қилинган',nothingOwed:'Қайтариладиган пул йўқ.',extraPayment:'Ортиқча тўланган',unusedLeft:'Хариддан қолган',noAccountKey:'Мижоз ҳисобини қабул қилиш калити ўрнатилмаган. Усиз бекор қилинган буюртма пули қайтарилмайди.',
  toReturn:'Қайтариладиган пул',stepAccount:'Мижоз ҳисобини кутяпти',stepCheck:'Ҳисобни текширинг',stepApprove:'Тасдиқланг',stepTransfer:'Ўтказиб, ёзинг',noMoneyCame:'Бу буюртмага пул тушмаган.',
  checkHint:'Тўлиқ рақамни мижоздан сўранг.',approveHint:'Аввал тасдиқланг, кейин банкда ўтказинг.',transferHint:'Банкда ўтказганингиздан кейин ёзинг.',waitsAccount:'Мижоз пул қайтадиган ҳисобини ёзиши керак.',
  checkAccount:'Ҳисобни текшириш',bankName:'Банк номи',fullAccount:'Тўлиқ ҳисоб ёки карта рақами',accountProof:'Ҳисоб эгаси кўринган расм',buyerAsked:'Мижоз айнан шу ҳисобни сўраган',accountDiffers:'Мижоз ёзган ҳисобга мос келмади.',accountChecked:'Ҳисоб текширилди',badAccount:'Банк, рақам ва расмни киритинг, белгини қўйинг.',
  approveRefund:'Қайтаришни тасдиқлаш',refundApproved:'Тасдиқланди, энди банкда ўтказинг',recordTransfer:'Ўтказмани ёзиш',transferProof:'Ўтказма чеки',sentAt:'Ўтказилган вақти (Душанбе)',lastFour:'Мижоз ҳисобининг охирги 4 белгиси',iSent:'Пулни мижозга ўзим ўтказдим',refundSaved:'Қайтарилгани ёзилди',badTransfer:'Чек, рақам, вақт ва ҳисобни киритинг, белгини қўйинг.',transferDiffers:'Сумма, вақт ёки ҳисоб мос келмади.',
  accounts:'Қабул ҳисоблари',noAccounts:'Ҳисоб йўқ. Ҳисобсиз Хитой тўлови очилмайди.',works:'Ишлаяпти',shut:'Ёпиқ',addAccount:'Ҳисоб қўшиш',owner:'Эгасининг номи',accountNumber:'Ҳисоб ёки карта рақами',accountHint:'Аввал ёпиқ қўшилади, кейин очасиз.',accountAdded:'Ҳисоб қўшилди',badMethod:'Банк, эгаси ва рақамни киритинг.',
  openAccount:'Ҳисобни очиш',closeAccount:'Ҳисобни ёпиш',closeAccountAsk:'Янги тўловлар бу ҳисобга юборилмайди. Юборилган тўловларни кейин ҳам текширасиз.',bankPermit:'Банк рухсати ҳужжати (бўлса)',noPermit:'Банк ҳужжати йўқ',permitUntil:'Рухсат қайси кунгача',collectingOff:'Шартномада «Тўловни ўз ҳисобимга қабул қиламан» белгиланмаган, тўлов очилмайди.',permitHint:'Ҳужжатсиз очсангиз, «банк ҳужжати йўқ» деб ёзилади. Ҳужжат муддати тугаса, тўлов очилмайди.',checkedNumber:'Банк ва рақамни текширдим',forShop:'Ҳужжатда банк дўкон тўловларига рухсат берган',accountOpened:'Ҳисоб очилди',accountClosed:'Ҳисоб ёпилди',badPermit:'Банк ва рақам белгисини қўйинг. Ҳужжат билан муддати ва рухсат белгиси ҳам керак.',nameDiffers:'Ҳисоб эгаси шартнома шартларидаги сотувчи билан бир хил бўлсин.',
  limits:'Пул чегаралари',budget:'Бюджет, сомони',reserve:'Тегилмайдиган захира, сомони',minMargin:'Энг кам фойда, %',targetMargin:'Мақсад фойда, %',limitsHint:'Бюджет ва захирасиз Хитой тўлови очилмайди.',limitsSaved:'Чегаралар сақланди',badLimits:'Сонларни текширинг: энг кам фойда мақсаддан катта бўлмасин.',shortage:'Мажбуриятларни қоплашга пул етмаяпти.',
  ledger:'Ҳисоб дафтари',noEntries:'Бу даврда ёзув йўқ.',days7:'7 кун',days30:'30 кун',days90:'90 кун',cashOnly:'Касса',debts:'Қарзлар',costs:'Харажат',more:'Яна',proofMissing:'Далил йўқ',
  workTime:'Иш вақтим',workHours:'Шу ҳафта неча соат',hourValue:'Бир соат қиймати, сомони',weekCost:'Ҳафта қиймати',workHint:'Бу харажат эмас, фақат ўзингиз учун ҳисоб.',badHours:'Соатни 0 дан 168 гача ёзинг.',earlier:'Олдинги ҳафта',later:'Кейинги ҳафта',weekOf:'Ҳафта',
  noLetters:'Очиқ хат йўқ.',answer:'Жавобингиз',sendAnswer:'Жавоб бериш',answered:'Жавоб юборилди',shortAnswer:'Жавоб ёзинг.',openLetters:'Очиқ',closedLetters:'Ёпилган',letterGone:'Бу хат аллақачон ёпилган.',
  alertTitle:'Огоҳлантириш',alertGone:'Бу масала ҳал бўлган.',toProduct:'Маҳсулотни очиш',settle:'Ҳал бўлди',settled:'Ҳал бўлди деб белгиланди',
  // native quote prep & parcel tracking/delivery
  editDraft:'Нарх қораламаси',prepareSource:'Манба текшируви',startSearch:'Қидирувни бошлаш',sourcingStarted:'Қидирув тайёрланди',
  shippingEst:'Карго тахмини, сомони',tentativeTotal:'Тахминий жами, сомони',expiryHours:'Амал муддати, соат',badQuoteDraft:'Қийматлар ва муддатни (1–720 соат) тўғри киритинг.',quoteDraftSaved:'Қоралама сақланди',
  sourceUrl:'Сотувчи ҳаволаси (HTTPS)',unitCostSrc:'Дона нархи',availQty:'Сотувчида бор сони',parcelGrams:'Вазни, грамм (ихтиёрий)',sourceDoc:'Сотувчи саҳифаси расми',sourceValidUntil:'Қайси кунгача амал қилади',
  confirmSourceNonDisc:'Чегирмасиз оддий нархни текширдим',confirmSourceTerms:'Товар ва етказиш шартларини текширдим',badQuoteSource:'Ҳавола, нарх, сони, расм, муддат ва икки белги керак.',quoteSourceSaved:'Манба тасдиқланди',
  editTrack:'Трек рақамини ёзиш',newTrackCode:'Янги трек рақами',badTrack:'Трек рақамини тўғри киритинг (камида 2 белги).',
  deliveryTitle:'Уйга етказиш (карго)',deliveryRecipient:'Қабул қилувчи',deliveryPhase:'Ҳолати',deliveryFee:'Етказиш нархи',
  deliveryRequestSent:'Каргога сўров юборилди',deliveryQuote:'Етказиш нархини киритиш',deliveryDispatch:'Юборилганини тасдиқлаш',deliveryUnknown:'Юборилиши номаълум',deliveryNotSent:'Юборилмади',
  deliveryTermsTj:'Шартлар (тожикча)',deliveryTermsRu:'Шартлар (русча)',deliveryRequestProof:'Сўров далили',deliveryQuoteProof:'Карго таклифи расми',deliveryDispatchProof:'Юбориш чеки',deliveryAttemptProof:'Уриниш далили',deliveryCancelProof:'Бекор қилиш далили',
  confirmSameCarrier:'Айнан шу карго, қути ва манзил',confirmSameDispatched:'Айнан шу карго жўнатди',confirmNoCompeting:'Бошқа етказиш очилмаган',badDelivery:'Майдонлар, далил ва белгини текширинг.',
  // carriers
  carriersTitle:'Карго ташувчилар',activeCarriers:'Фаол ва қоралама',archivedCarriers:'Архив',noCarriers:'Ташувчи йўқ.',newCarrier:'Ташувчи қўшиш',
  carrierCode:'Код (лотин)',carrierName:'Номи',serviceMode:'Тури',modeOrdinary:'Оддий',modeAir:'Ҳаво',billingBasis:'Ҳисоб асоси',
  basisKg:'Килограмм',basisM3:'Куб метр',basisMax:'Вазн/ҳажм (каттаси)',basisFlat:'Ҳар қути',tariffRate:'Тариф нархи',etaMin:'Камида, кун',etaMax:'Кўпи билан, кун',
  warehouseAddr:'Олиб кетиш омбори манзили',warehouseContact:'Омбор алоқаси',badCarrier:'Барча майдонларни тўғри тўлдиринг.',
  activateCarrier:'Фаоллаштириш',disableCarrier:'Тўхтатиш',carrierDoc:'Тариф ҳужжати',confirmTariff:'Ҳужжатдаги тарифни текширдим',supportsLastMile:'Уйга етказиш бор',
  coverageTitle:'Шаҳарлар қамрови',addCoverage:'Қамров қўшиш',noCoverage:'Ҳали қамров йўқ.',pickupName:'Олиб кетиш нуқтаси',pickupAddr:'Нуқта манзили',confirmPickup:'Нуқта ва шаҳарни текширдим',
  localitiesTitle:'Йўналиш шаҳарлари',addLocality:'Шаҳар қўшиш',locCode:'Код (лотин)',locTj:'Номи (тожикча)',locRu:'Номи (русча)',regionType:'Тури',city:'Шаҳар',district:'Туман',
  opLocality:'Операцион шаҳар',custLocality:'Мижоз шаҳри',noLocalities:'Шаҳар йўқ.',badLocality:'Код ва иккала тилда номини киритинг.',badCoverage:'Шаҳарлар, нуқта, ҳужжат ва белгини текширинг.',
  // bundles & replenishment
  bundlesTitle:'Тўплам ва омбор тўлдириш',bundleTab:'Тўплам',replenishTab:'Тўлдириш',pickProduct:'Маҳсулотни танланг',
  bundleRecipe:'Тўплам таркиби',noRecipe:'Таркиб ҳали белгиланмаган.',potentialKits:'Йиғиш мумкин',potentialNote:'Бу тайёр омбор эмас, фақат қисмлардан ҳисобланган сони.',
  packHistory:'Йиғиш тарихи',noPacks:'Ҳали тўплам йиғилмаган.',editRecipe:'Таркибни сақлаш',recipeLines:'Қисм SKU ва сони (ҳар қатор: sku_id:сони)',recipeHint:'Масалан: sku_abc...:2',
  packNow:'Тўплам йиғиш',packQty:'Нечта тўплам',warehouseLoc:'Омбор',whDushanbe:'Душанбе омбори',whChina:'Хитой омбори',badRecipe:'Камида битта тўғри sku_id:сони қаторини ёзинг.',badPack:'Тўғри сон киритинг.',packedOk:'Тўплам омборга йиғилди',
  replenishTitle:'Тўлдириш тавсияси',positionQty:'Жорий захира',ropQty:'Тўлдириш нуқтаси',targetQty:'Мақсад сони',suggestedQty:'Тавсия сони',advisoryNote:'Фақат маслаҳат: автоматик харид қилинмайди.',
  // finance summary & LakLak facts/commissions
  financeSummaryTitle:'Молиявий ҳисобот ва CSV',chAll:'Барчаси',chChina:'Хитойдан',
  revTotal:'Тасдиқланган тушум',costTotal:'Харажатлар',netProfit:'Соф фойда',cashBal:'Касса қолдиғи',liabTotal:'Мажбуриятлар',invVal:'Омбор қиймати',unverifiedProofs:'Тасдиқланмаган далиллар',
  downloadCsv:'CSV юклаб олиш',csvDone:'CSV юклаб олинди',
  laklakSummaryTab:'Жамланма',laklakFactsTab:'Фактлар',laklakCommTab:'Комиссия',
  addFact:'Факт қўшиш',noFacts:'Факт йўқ.',factKind:'Факт тури',factKey:'Ташқи рақам (калит)',factGross:'Умумий сумма, сомони',factFee:'Комиссия, сомони',factNet:'Соф сумма, сомони',factDoc:'Далил ҳужжати',badFact:'Калит, ҳужжат ва суммани текширинг.',factSaved:'Факт сақланди',
  addCommission:'Комиссия профили',noCommissions:'Комиссия профили йўқ.',profCode:'Профил коди',catKey:'Бўлим калити',ratePct:'Фоиз, % (бўш = номаълум)',commBasis:'Асос',basisGross:'Ялпи савдо',basisNet:'Қайтаришдан кейин',basisFixed:'Донасига',effectiveFrom:'Бошланиш куни',effectiveTo:'Тугаш куни (ихтиёрий)',commDoc:'Шартнома ҳужжати',badCommission:'Код, бўлим, сана ва ҳужжатни текширинг.',commissionSaved:'Комиссия профили сақланди',
  // marketing
  marketingTitle:'Маркетинг',destTab:'Каналлар',matTab:'Материаллар',expTab:'Экспериментлар',
  postingOn:'Автоматик пост чиқариш ёқилган.',postingOff:'Пост чиқариш байроғи ёпиқ (тайёргарлик режими).',
  addDest:'Канал қўшиш',noDests:'Канал йўқ.',platform:'Платформа',provider:'Провайдер',handle:'Канал номи (@...)',extAccountRef:'Ташқи аккаунт ID',badDest:'Ном ва аккаунт ID ни тўғри киритинг.',
  enableDest:'Ёқиш (Face ID)',pauseDest:'Тўхтатиш',verifyDest:'Тасдиқлаш (Face ID)',
  addMaterial:'Материал қўшиш',noMaterials:'Материал йўқ.',creativeKey:'Креатив калити',matVersion:'Версия (1, 2, ...)',headline:'Сарлавҳа',bodyCopy:'Матн',matLocale:'Тили',badMaterial:'Калит, версия, маҳсулот, сарлавҳа ва матнни киритинг.',
  publishPost:'Пост чиқариш (Face ID)',pubList:'Постлар',noPubs:'Ҳали пост юборилмаган.',chooseDest:'Қайси каналга',pubQueued:'Пост навбатга қўйилди',pubBlocked:'Пост текширувдан ўтмади.',noVerifiedDests:'Аввал канални тасдиқланг ва ёқинг.',
  resumeHeld:'Давом эттириш',cancelPub:'Бекор қилиш',reconcilePub:'Чиққанини тасдиқлаш',pubReceipt:'Zernio чеки рақами',extPostId:'Пост ID',extPostUrl:'Пост ҳаволаси (ихтиёрий)',badPubReconcile:'Чек ва пост ID ни тўғри киритинг.',
  noExperiments:'Эксперимент йўқ.',expOutcome:'Натижа',viewsCount:'Кўришлар',clicksCount:'Босишлар',convOrders:'Боғланган сотувлар',revenue:'Тушум',returnedSum:'Қайтарилган',costSum:'Харажат',noCampaignOutcome:'Кампания натижаси ҳали йўқ.',limitation:'Чеклов',nextStep:'Кейинги қадам',
  evalExp:'Тажрибани баҳолаш',expKind:'Тажриба тури',expMaterial:'Тасдиқланган материал',noApprovedMaterials:'Аввал камида битта тайёр ёки чиқарилган материал керак.',baseRev:'Асос версия (v1)',varRev:'Янги версия (v2)',hypothesis:'Фараз (камида 10 белги)',baseFrom:'Асос давр (дан)',baseTo:'Асос давр (гача)',varFrom:'Янги давр (дан)',varTo:'Янги давр (гача)',baseCost:'Асос харажат, сомони (ихтиёрий)',varCost:'Янги харажат, сомони (ихтиёрий)',approvalRef:'Харажат тасдиқ рақами (харажат > 0 бўлса)',badExp:'Материал, версия (v2 > v1), фараз (10+ белги) ва тугаган саналарни текширинг.',expSaved:'Тажриба баҳоланди',
  packShortage:'Омборда тўплам қисмлари етишмайди.',noLocalitiesYet:'Аввал йўналиш шаҳарларини қўшинг.',
  // recommendations
  recTitle:'Тавсия қоидалари',noRecs:'Тасдиқланган жуфтлик йўқ.',addRec:'Жуфтлик қўшиш',srcProduct:'Асосий маҳсулот',compProduct:'Қўшимча маҳсулот',
  relationKind:'Боғлиқлик тури',relWorkbook:'Дафтар жуфти',relWriting:'Ёзув машқи',relFlashcards:'Карточкалар',relAudio:'Аудио қўшимча',relBundle:'Тўплам қўшимчаси',
  recDoc:'Асос ҳужжати',confirmLearning:'Ўқувчига фойдали боғлиқликни текширдим',disableRec:'Ўчириш',badRec:'Икки турли маҳсулот, ҳужжат ва белги керак.',verified:'Тасдиқланган',
  // P7 rewards
  rewardsTitle:'Мукофот кампаниялари',rewardsOn:'Мукофотлар фаол.',rewardsOff:'Мукофот байроғи ёпиқ (тайёргарлик режими).',noRewards:'Кампания йўқ.',addReward:'Янги кампания',
  rewardKind:'Кампания тури',kindProQr:'Доналик Pro QR',kindMilestone:'Ютуқ купони (ЛакЛак)',benefitType:'Фойда тури',benProDays:'Pro кунлар',benProPct:'Pro чегирма, %',benLaklak:'ЛакЛак купон',
  benefitVal:'Қиймати',summaryTj:'Қисқа тавсиф (тожикча)',summaryRu:'Қисқа тавсиф (русча)',milestoneCode:'Ютуқ коди (купон учун мажбурий)',eligRule:'Кимга берилади',eligNewFree:'Янги ёки бепул',eligAll:'Барча текширилган',eligMilestone:'Ютуқ тасдиқланган',
  maxGrants:'Энг кўп сони',budgetSum:'Бюджет, сомони',unitCostSum:'Бир дона харажати, сомони',rewardDoc:'Асос ҳужжати',badReward:'Тур, фойда тури, ютуқ коди, бюджет, саналар ва ҳужжатни текширинг.',
  activateReward:'Фаоллаштириш (Face ID)',pauseReward:'Тўхтатиш',endReward:'Тугатиш',mintCodes:'QR код чиқариш',mintCount:'Нечта код (1–100)',mintedCodes:'Чиқарилган кодлар',
  loadCoupons:'Купон юклаш',couponLines:'Купон кодлари (ҳар қаторда битта, 4–80 белги)',couponsLoaded:'Купонлар юкланди',badCoupons:'Ҳар бир купон 4–80 белги бўлиши ва ҳужжат танланиши керак.',reconcileClaim:'Номаълум сўровни ечиш',claimCodeId:'Код ID (pqc_...)',claimConfirm:'Берилган деб тасдиқлаш',claimRelease:'Берилмаган (бўшатиш)',parentGrantRef:'HSK AI тасдиқ рақами',badClaim:'Код ID ни ва тасдиқ рақамини текширинг.',
  // feedback & ops
  feedbackTitle:'Мижоз фикрлари',epTab:'Сўровлар',insTab:'Хулосалар',feedbackOn:'Фикр сўраш ёқилган',feedbackOff:'Фикр сўраш ўчиқ',toggleFeedback:'Ҳолатни ўзгартириш',
  noEpisodes:'Сўров йўқ.',replyEpisode:'Жавобни ёзиш',suppressEpisode:'Тўхтатиш',replyCat:'Жавоб тоифаси',replyNote:'Изоҳ (ихтиёрий)',suppressReason:'Тўхтатиш сабаби',
  noInsights:'Хулоса йўқ.',addInsight:'Хулоса қўшиш',evKind:'Манба тури',evObserved:'Кузатилган хулқ',evVoluntary:'Ихтиёрий фикр',evHypothesis:'Фараз',topic:'Мавзу',summaryText:'Қисқа хулоса',sampleSize:'Намуна сони',limitNote:'Чеклов изоҳи (20 дан кам бўлса мажбурий)',proposedAction:'Таклиф (ихтиёрий)',badInsight:'Мавзу, хулоса ва (20 дан кам бўлса) чеклов изоҳини киритинг.',
  opsTitle:'Telegram, квота ва тарих',tgTab:'Telegram',quotaTab:'Квоталар',repTab:'Ҳисобот',auditTab:'Тарих',
  tgChatId:'Telegram чат ID',quietStart:'Тинч соат (бошланиш)',quietEnd:'Тинч соат (тугаш)',tgNotSet:'Telegram огоҳлантириш канали уланмаган.',badTg:'Чат ID ва соатларни (0–23) текширинг.',
  noQuotas:'Квота текшируви йўқ.',addQuota:'Квота ёзиш',resKind:'Ресурс',measuredVal:'Ўлчанган қиймат',limitVal:'Лимит',unitLabel:'Бирлик',badQuota:'Ресурс ва бирликни киритинг.',
  genReport:'Ҳисобот тузиш',repGrain:'Давр',grainDaily:'Кунлик',grainWeekly:'Ҳафталик',grainMonthly:'Ойлик',repDate:'Сана',repCompletedHint:'Тугаган кун, ҳафта ёки ой санасини танланг.',repReady:'Ҳисобот тайёрланди',repHistory:'Охирги ҳисоботлар',noRepHistory:'Ҳали сақланган ҳисобот йўқ.',noAudit:'Амаллар тарихи бўш.',
};
const blockers={custom_scope:'Бу маҳсулот умумий каталогга кирмайди.',no_active_category:'Бўлим танланмаган.',prohibited_or_unlawful_goods:'Маҳсулот қоидаларга мос эмас.',
  missing_localized_copy:'Тожикча ёки русча матн етишмайди.',unsupported_claim:'Тасдиқланмаган ваъда бор, матндан олинг.',sku_retired:'Бу тур ёпилган.',invalid_channel:'Савдо йўли мос эмас.',
  missing_channel_destination:'LakLak ҳаволаси йўқ.',missing_verified_source_cost:'Манба нархи тасдиқланмаган.',missing_source_cost:'Манба нархи тасдиқланмаган.',not_available:'Маҳсулот тугаган ёки қолдиғи номаълум.',
  stale_availability:'Нарх ва қолдиқни қайта текширинг.',missing_price:'Нарх йўқ.',missing_or_revoked_media_rights:'Тасдиқланган расм йўқ.',missing_landed_cost_basis:'Етказиш таннархи тасдиқланмаган.',
  missing_margin_policy:'Фойда чегараси сақланмаган.',below_min_margin:'Нарх фойда чегарасидан паст.',invalid_price:'Нарх нотўғри.',price_policy_unwired:'Нарх текшируви ёпиқ.'};
const videoErrors={not_mp4:'Файл MP4 эмас.',not_faststart:'Видео интернет учун тайёрланмаган. Телефонда қайта сақлаб юкланг.',video_codec:'Видео тури мос эмас (H.264 керак).',audio_codec:'Овоз тури мос эмас (AAC керак).',too_short:'Видео 5 сониядан қисқа.',too_long:'Видео 120 сониядан узун.'};
const jobKinds={'catalog.intake':'Маҳсулот қабули','catalog.source_check':'Нархни текшириш',verify_source:'Манбани текшириш',check_price:'Нархни текшириш',review_media:'Расмни текшириш',publish_offer:'Сайтга чиқариш',marketing_publish:'Пост чиқариш'};
const jobStates={QUEUED:'Навбатда',RUNNING:'Ишланяпти',RETRY_WAIT:'Қайта уринади',BLOCKED:'Тўхтаган',SUCCEEDED:'Бажарилди',FAILED:'Хато',CANCELLED:'Бекор қилинган'};
const jobSteps={take_over:'Ўзим қиламан',hand_back:'Агентга қайтариш',unblock:'Давом эттириш',cancel:'Бекор қилиш',complete:'Бажарилди',done:'Амалга ошган',not_done:'Амалга ошмаган'};
const missingFields={channel:'савдо йўли',product:'маҳсулот',pack_qty:'тўплам сони',evidence:'расм',source_url:'ҳавола',source_identity:'аниқ тур',non_discounted_price:'оддий нарх',currency:'валюта',availability:'қолдиқ',cargo_cost:'юк нархи'};
// What the owner needs to know about an order, in one or two words.
const stages={inquiry_submitted:['Нарх тайёрланяпти','gray'],quote_pending:['Нарх тайёрланяпти','gray'],quote_ready:['Мижоз жавоби кутиляпти','gray'],expired:['Муддати ўтган','gray'],awaiting_payment:['Тўлов кутиляпти','gray'],completed:['Тугаган','green'],cancelled:['Бекор қилинган','gray'],exception:['Текшириш керак','red']};
const buying={ready_to_purchase:['Сотиб олинг','amber'],purchasing:['Сотиб олиняпти','gray'],exception:['Харидни текширинг','red']};
const moving={cargo_accepted:['Каргода','gray'],in_transit:['Йўлда','gray'],arrived_tj:['Тожикистонда','amber'],ready_for_collection:['Олиб кетишга тайёр','amber'],delivery_requested:['Етказиш сўралган','gray'],out_for_delivery:['Етказиляпти','gray'],received:['Олинган','green'],exception:['Етказишни текширинг','red']};
const purchaseStates={in_progress:'Жараёнда',outcome_unknown:'Натижа номаълум, қайта сотиб олманг',confirmed_purchased:'Сотиб олинган',failed_not_purchased:'Сотиб олинмади',cancelled_before_purchase:'Бекор қилинган'};
const batchStates={booked:'Банд қилинган',accepted:'Қабул қилинган',dispatched:'Йўлда',arrived:'Етиб келган',released:'Омборга чиқарилган'};
const custodyStates={booked:'Банд қилинган',supplier_warehouse:'Хитойдаги омборда',in_transit:'Йўлда',arrived_tj:'Тожикистонда',released_to_warehouse:'Омборда',handed_over:'Топширилган'};
const returnReasons={cancel_before_purchase:'Хариддан олдин бекор қилиш',delay_or_non_delivery:'Кечиккан ёки етмаган',defect_or_damaged:'Нуқсон ёки шикаст',wrong_or_missing_item:'Нотўғри ёки етишмаган',other_lawful_remedy:'Бошқа сабаб'};
const returnPlaces={pre_purchase:'Ҳали сотиб олинмаган',in_transit:'Йўлда',at_warehouse:'Омборда',received:'Мижозда'};
const returnStates={active:['Кўриб чиқилмоқда','amber'],unknown_reconciling:['Ўтказма текшириляпти','red'],closed:['Ёпилган','gray'],refunded:['Қайтарилган','green']};
const refusals={unreadable_image:'Расм ўқилмайди',amount_mismatch:'Сумма мос эмас',wrong_account:'Бошқа ҳисоб',missing_reference:'Амал рақами йўқ',duplicate_screenshot:'Такрор юборилган',not_found_in_bank_yet:'Банкда ҳали йўқ'};
const payStates={awaiting_transfer:['Кутиляпти','gray'],receipt_submitted_pending_owner:['Чекни текширинг','amber'],verified_paid:['Тасдиқланган','green'],expired_unpaid:['Муддати ўтган','gray']};
const refundSteps={account:'stepAccount',check:'stepCheck',approve:'stepApprove',transfer:'stepTransfer'};
const entries={cash:'Касса',customer_advance_liability:'Мижоз бўнаги',agency_principal_liability:'Мижоз пули',agency_principal_expense:'Мижоз пулидан харажат',inventory:'Товар',receivable:'Олинадиган пул',recognized_revenue:'Тушум',agency_fee_revenue:'Хизмат ҳақи',cogs:'Таннарх',seller_freight_expense:'Карго харажати',operating_expense:'Иш харажати',refund_liability:'Қайтариладиган пул',supplier_recovery:'Сотувчи қайтаргани',informational:'Маълумот'};
const moves={intake:'Қабул қилинди',reserve:'Банд қилинди',release_reserve:'Банддан олинди',consume:'Берилди',return_restore:'Қайтди',freeze:'Баҳсли деб ажратилди'};
const deliveryPhases={carrier_pending:'Карго кутилмоқда',awaiting_consent:'Мижоз розилиги кутилмоқда',delivery_consented:'Мижоз рози',delivery_dispatched:'Жўнатилган',dispatch_outcome_unknown:'Жўнатилиши номаълум',delivery_unavailable:'Етказиш йўқ',review_required:'Текширув керак'};
const factKinds={sale:'Сотилган',return:'Қайтган',settlement:'Ўтказма',fee:'Комиссия',intake:'Омборга қабул',stock:'Қолдиқ',listing:'Эълон'};
const capStates={UNVERIFIED:'Тасдиқланмаган',VERIFIED:'Тасдиқланган',PAUSED:'Тўхтатилган',REVOKED:'Бекор қилинган'};
const matStates={DRAFT:'Қоралама',READY:'Тайёр',BLOCKED:'Тўсилган',PUBLISHED:'Чиқарилган',ARCHIVED:'Архив'};
const pubStates={QUEUED:'Навбатда',DISPATCHING:'Юбориляпти',PUBLISHED:'Чиқарилди',UNKNOWN:'Номаълум',BLOCKED:'Тўсилган',HELD:'Тўхтатилган',CANCELLED:'Бекор қилинган'};
const fbReplyCats={price_unclear:'Нарх ноаниқ',delivery_time:'Етказиш муддати',stock_or_variant:'Қолдиқ ёки тури',payment_method:'Тўлов усули',changed_mind:'Фикри ўзгарди',other:'Бошқа'};
const fbSuppressReasons={opted_out:'Мижоз рад этди',completed_purchase:'Харид қилинди',payment_pending_or_uncertain:'Тўлов кутилмоқда',account_deleted:'Ҳисоб ўчирилган',channel_blocked:'Канал блокланган'};
const repCompleteness={complete:'Тўлиқ',partial:'Қисман',unknown:'Номаълум'};
const repGrains={daily:'Кунлик',weekly:'Ҳафталик',monthly:'Ойлик'};
const auditCats={payment:'Тўловлар',returns:'Қайтаришлар',products:'Маҳсулотлар',delivery:'Етказиш',marketing:'Маркетинг',orders:'Буюртмалар',access:'Кириш'};
const auditOutcomes={allowed:'Бажарилди',applied:'Бажарилди',replayed:'Такрор',denied:'Рад этилди',rejected:'Рад этилди',conflict:'Ўзгарган'};
const expKinds={approved_copy_revision:'Тасдиқланган матн янгиланиши',relevant_kit_offer:'Тўплам таклифи',approved_pro_bonus:'Тасдиқланган Pro бонус',learning_first_recommendation:'Ўқув тавсияси',repeat_referral_check:'Қайта тавсия текшируви'};
const expErrors={material_not_approved:'Танланган материалнинг иккала версияси ҳам тайёр/чиқарилган бўлиши керак.',invalid_revision_order:'Янги версия рақами асос версиядан катта бўлиши керак.',invalid_measurement:'Саналар ўтмишда ва тўғри тартибда бўлиши керак.',owner_approval_required_for_cost:'Харажат > 0 бўлса тасдиқ рақами мажбурий.',invalid_experiment_kind:'Тажриба тури нотўғри.',automatic_spend_forbidden:'Автоматик харажат тақиқланган.',prohibited_standalone_lead_magnet:'Бу тур тақиқланган.',deferred_b2b_outreach:'B2B йўналиши кейинга қолдирилган.'};
const expOutcomes={retain:'Қолдириш',revise:'Қайта кўриш',revert:'Қайтариш',unknown_insufficient_evidence:'Далил етарли эмас'};
const relKinds={workbook_pair:'Дафтар жуфти',writing_practice:'Ёзув машқи',flashcards_pair:'Карточкалар',audio_companion:'Аудио қўшимча',study_bundle_addon:'Тўплам қўшимчаси'};
const rwStates={DRAFT:'Қоралама',ACTIVE:'Фаол',PAUSED:'Тўхтатилган',ENDED:'Тугаган'};
const rwKinds={per_unit_pro_qr:'Доналик Pro QR',milestone_laklak_coupon:'Ютуқ купони'};
const HOUR=3600000,PHOTO_TYPES=['image/jpeg','image/png','image/webp'],MAX_PHOTO=10*1024*1024,SIDE=1080;

window.HSKAI_ADMIN_SHOP=ui=>{
  const {esc,icon,date,skeleton}=ui,$=id=>document.getElementById(id);
  const w=key=>words[key]??key;
  let warning=null,filter='all',query='',products=[],categories=[],open=null,made=null,jobs=[],jobsView='attention',drafts=[],draft=null,orders=[],finished=null,orderView='requests',order=null,shipment=null,parcel=null,returned=[],returnView='active',returnCase=null,letters=[],lettersView='open',letter=null,attempts=new Map(),pictures=new Map(),life=0,carrierList=[],activeCarrier=null,bundleTarget=null,mktDests=[],mktMats=[],mktExps=[],activeMat=null,activePub=null,recData=null,rewardList=[],activeReward=null,fbEpisodes=[],activeEpisode=null;
  const button=(label,verb,look='',arg='')=>`<button type="button" class="btn ${look}" data-shop="${verb}"${arg?` data-arg="${esc(arg)}"`:''}>${esc(w(label))}</button>`;
  const row=(label,verb,{arg='',glyph='folder',note='',pill='',tone=''}={})=>`<button type="button" class="management-row" data-shop="${verb}"${arg?` data-arg="${esc(arg)}"`:''}><span class="management-row-icon">${icon(glyph)}</span><strong>${esc(label)}${note?`<small>${esc(note)}</small>`:''}</strong>${pill?`<span class="pill ${tone}">${esc(pill)}</span>`:''}${icon('chevron')}</button>`;
  const list=(rows,empty)=>rows.length?`<div class="management-list">${rows.join('')}</div>`:`<p class="source-note">${esc(w(empty))}</p>`;
  const part=(title,body)=>`<section class="management-section">${title?`<h2>${esc(w(title))}</h2>`:''}${body}</section>`;
  const field=(id,label,control)=>`<div class="form-field"><label for="${id}">${esc(w(label))}</label>${control}</div>`;
  const input=(id,label,value='',extra='')=>field(id,label,`<input id="${id}" class="input" value="${esc(value??'')}" ${extra}>`);
  const area=(id,label,value='',max=4000)=>field(id,label,`<textarea id="${id}" class="input" rows="4" maxlength="${max}">${esc(value??'')}</textarea>`);
  const pick=(id,label,options,value)=>field(id,label,ui.segmented(id,options.map(([key,text])=>[key,w(text)]),value));
  const choose=(id,label,options,value='')=>field(id,label,`<select id="${id}" class="input">${options.map(([key,text])=>`<option value="${esc(key)}" ${key===value?'selected':''}>${esc(w(text))}</option>`).join('')}</select>`);
  // The native input keeps its events; its face and the picture chosen are ours.
  const file=(id,label,accept)=>`<div class="form-field"><span class="shop-label">${esc(w(label))}</span><div class="file-pick"><input id="${id}" class="file-input shop-file" type="file" accept="${accept}"><label class="btn soft" for="${id}">${esc(w('choose'))}</label></div></div>`;
  function chosen(control){const picked=control.files?.[0],label=control.nextElementSibling;if(!picked)return;label.textContent=picked.name;
    control.parentElement.querySelector('.shop-photo')?.remove();if(!picked.type.startsWith('image/'))return;
    const view=document.createElement('img');view.className='shop-photo is-full';view.alt='';view.src=URL.createObjectURL(picked);view.onload=()=>URL.revokeObjectURL(view.src);control.parentElement.prepend(view);}
  const problem='<p class="alert" id="shopProblem" role="alert" hidden></p>';
  // Opening the next screen clears the shell's message, so it is shown there again.
  let told='';
  const notice=text=>{told=text;ui.notice(text);setTimeout(()=>{told='';},0);};
  const say=text=>{const node=$('shopProblem');if(node){node.textContent=text;node.hidden=!text;if(text)node.scrollIntoView({block:'nearest'});}else if(text)notice(text);};
  const value=id=>$(id)?.value.trim()??'';
  const somoni=minor=>Number.isInteger(minor)?new Intl.NumberFormat('uz-Cyrl',{minimumFractionDigits:minor%100?2:0,maximumFractionDigits:2}).format(minor/100)+' сомони':w('noPrice');
  const minor=text=>{const clean=text.replace(',','.').replace(/\s/g,'');return /^\d{1,6}(\.\d{1,2})?$/.test(clean)?Math.round(Number(clean)*100):null;};
  const signedMinor=text=>{const clean=text.replace(',','.').replace(/\s/g,'');return /^-?\d{1,6}(\.\d{1,2})?$/.test(clean)?Math.round(Number(clean)*100):null;};
  const status={PUBLISHED:['live','green'],DRAFT:['draft','gray'],UNPUBLISHED:['off','amber']};
  // A published product without a published price is not on the site.
  const stateOf=(item,live)=>item.status==='PUBLISHED'&&!live?'UNPUBLISHED':item.status;
  const name=item=>item.title_tj||item.title_ru||item.slug||w('untitled');

  // A write keeps its key until the Shop has answered, so pressing the same
  // button after a lost answer finds the first result and does nothing twice.
  // `exact` is for an action whose approval the Shop spends inside its own write:
  // there the passkey covers the body as it is, or `covers` when a private field
  // is only compared. `create` is for a new record: the key is part of what is approved.
  async function write(path,body,approve=null,method='POST'){
    const id=method+path+JSON.stringify(body),key=attempts.get(id)||crypto.randomUUID().replaceAll('-','');
    attempts.set(id,key);
    const headers={'Idempotency-Key':key};
    if(approve)headers['X-Step-Up-Receipt']=await ui.approve(approve.action,approve.target,approve.exact?approve.covers??body:{purpose:approve.create?'guarded_create':'panel_approval',operation_key:key,body});
    try{const data=await ui.api(path,{method,body,headers});attempts.delete(id);return data;}
    catch(error){if(error.status>=400&&error.status<500)attempts.delete(id);throw error;}
  }
  // The same file sent twice for the same purpose is one upload.
  const fileKey=(chosen,purpose)=>{const id=chosen.name+chosen.size+chosen.lastModified+purpose;if(!attempts.has(id))attempts.set(id,crypto.randomUUID().replaceAll('-',''));return attempts.get(id);};
  const upload=async(kind,blob,key)=>(await ui.api('/evidence?kind='+kind,{method:'POST',blob,headers:{'Idempotency-Key':key}})).id;
  const why=error=>error?.name==='NotAllowedError'||error?.name==='AbortError'||error?.message==='step_up_required'?w('cancelled')
    :error?.message==='paused'?w('paused'):error?.status>=400?w('failed'):error?.shopText||w('lost');

  // One task at a time in a form: the button says what is happening, and a
  // failure leaves everything the owner typed in place.
  async function run(control,task){
    if(!control||control.disabled)return;
    const at=life,label=control.textContent,drawer=ui.drawerId();
    const tell=text=>{if(control.isConnected)control.textContent=text;};
    control.disabled=true;tell(w('saving'));say('');
    try{await task(tell);}
    catch(error){
      if(at!==life||error?.message==='stale')return;
      if(error?.status===409&&reopen){notice(w('changed'));await reopen();return;}
      if(drawer===ui.drawerId())say(why(error));
    }finally{if(control.isConnected){control.disabled=false;control.textContent=label;}}
  }
  // A sheet that reads before it can be drawn. Leaving it drops the answer.
  // One step back has its own button; × still leaves for the section. What was
  // read before stays on screen while it is read again.
  let step=null,reopen=null;
  function place(title,body,foot,back,look=''){
    const kept=told;ui.close();ui.back(back);ui.drawer({text:title},body,foot,look);step=back;
    if(kept)ui.notice(kept);
    if(back)document.querySelector('.drawer-top')?.insertAdjacentHTML('afterbegin',`<button type="button" class="top-icon-btn shop-back" data-shop="back" aria-label="${esc(w('back'))}">${icon('back')}</button>`);
  }
  async function sheet(title,read,draw,{back=null,foot='',look='',known=null}={}){
    reopen=()=>sheet(title,read,draw,{back,foot,look});
    place(title,`<div class="shop-page">${skeleton('rows')}</div>`,'',back,look);
    const mine=ui.drawerId(),at=life;
    const show=data=>{
      const drawn=draw(data),body=$('drawerContent');
      if(drawn.title)$('drawerTitle').textContent=drawn.title;
      body.innerHTML=`<div class="shop-page">${drawn.body??drawn}</div>`;
      const bottom=$('drawerFoot'),buttons=drawn.foot??foot;
      if(bottom){bottom.innerHTML=buttons;bottom.hidden=!buttons;}
      hydrate(body);
    };
    if(known)show(known);
    try{
      const data=await read();
      if(mine!==ui.drawerId()||at!==life||known&&JSON.stringify(known)===JSON.stringify(data))return;
      show(data);
    }catch(error){
      if(mine!==ui.drawerId()||at!==life||known||error?.message==='stale')return;
      retry=reopen;
      $('drawerContent').innerHTML=`<p class="alert" role="alert">${esc(w('loadFailed'))}</p>${button('retry','retry')}`;
    }
  }
  let retry=null;

  // Private pictures come with the owner's token, so the page draws them from
  // memory; the same picture is read once.
  async function picture(id){
    if(!pictures.has(id)){
      const read=id.startsWith('med_')?ui.api(`/media/${id}/webp`,{as:'blob'})
        :ui.api(`/evidence/${id}/ticket`,{method:'POST',body:{}}).then(ticket=>ui.api('/evidence/content/'+ticket.token,{as:'blob'}));
      const at=life;
      pictures.set(id,read.then(blob=>{if(at!==life)throw new Error('stale');return {blob,url:URL.createObjectURL(blob)};}));
      pictures.get(id).catch(()=>pictures.delete(id));
    }
    return pictures.get(id);
  }
  const img=(id,look='')=>id?`<img class="shop-photo ${look}" data-shop-photo="${esc(id)}" alt="">`:`<span class="shop-photo ${look}" aria-label="${esc(w('noPhoto'))}">${icon('bag')}</span>`;
  function hydrate(root){
    for(const node of root?.querySelectorAll('img[data-shop-photo]:not([src])')??[])
      picture(node.dataset.shopPhoto).then(({url})=>{node.src=url;},()=>{node.classList.add('is-missing');});
  }

  // The picture a buyer sees is a square WebP. Safari cannot write WebP, so one
  // small encoder is read when the first photo is added.
  let encoder=null;
  async function square(photo){
    const image=await createImageBitmap(photo);
    try{
      const canvas=document.createElement('canvas');canvas.width=canvas.height=SIDE;
      const draw=canvas.getContext('2d');draw.fillStyle='white';draw.fillRect(0,0,SIDE,SIDE);draw.imageSmoothingQuality='high';
      const scale=SIDE/Math.max(image.width,image.height),width=Math.round(image.width*scale),height=Math.round(image.height*scale);
      draw.drawImage(image,Math.round((SIDE-width)/2),Math.round((SIDE-height)/2),width,height);
      encoder??=import('/admin/assets/webp-encoder.js').then(({default:start})=>start({noInitialRun:true,locateFile:()=>'/admin/assets/webp-encoder.wasm'}));
      encoder.catch(()=>{encoder=null;});
      const bytes=(await encoder).encode(draw.getImageData(0,0,SIDE,SIDE).data,SIDE,SIDE,{quality:82,target_size:0,target_PSNR:0,method:4,sns_strength:50,
        filter_strength:60,filter_sharpness:0,filter_type:1,partitions:0,segments:4,pass:1,show_compressed:0,preprocessing:0,autofilter:0,partition_limit:0,
        alpha_compression:1,alpha_filtering:1,alpha_quality:100,lossless:0,exact:0,image_hint:0,emulate_jpeg_size:0,thread_level:0,low_memory:0,near_lossless:100,use_delta_palette:0,use_sharp_yuv:0});
      if(!bytes)throw new Error('encode');
      return new Blob([bytes],{type:'image/webp'});
    }finally{image.close();}
  }
  const photoFile=id=>{const chosen=$(id)?.files?.[0]??null;if(chosen&&(!PHOTO_TYPES.includes(chosen.type)||!chosen.size||chosen.size>MAX_PHOTO))throw Object.assign(new Error('photo'),{shopText:w('badPhoto')});return chosen;};
  // The owner's own photo: drawn, sent and approved in one go.
  async function ownPhoto(sku,chosen,titles,step){
    step(w('photoBusy'));
    const at=life,evidence=await upload('listing_capture',await square(chosen),fileKey(chosen,sku));
    if(at!==life)throw new Error('stale');
    const {media}=await write('/media',{sku_id:sku,evidence_id:evidence,rights_state:'VERIFIED_OWNED',alt_tj:titles.tj,alt_ru:titles.ru});
    await write(`/media/${media.id}/review`,{expected_revision:media.revision,rights_state:'VERIFIED_OWNED',accuracy_state:'APPROVED',accuracy_blocker:null,alt_tj:titles.tj,alt_ru:titles.ru});
  }

  // ------------------------------------------------------------ the list
  const shown=()=>products.filter(item=>(filter==='all'||stateOf(item,item.published_offer_count)===filter)&&(!query||`${item.title_tj} ${item.title_ru} ${item.slug}`.toLocaleLowerCase('ru').includes(query)));
  function productRows(){
    const rows=shown().map(item=>{
      const [label,tone]=status[stateOf(item,item.published_offer_count)]??['unknown','gray'];
      const note=[somoni(item.price_tjs_minor),item.stale_offer_count&&item.status==='PUBLISHED'?w('stale'):item.pending_evidence_count?w('asks'):''].filter(Boolean).join(' · ');
      return `<button type="button" class="management-row shop-product-row" data-shop="product" data-arg="${esc(item.id)}">${img(item.photo_id)}<strong>${esc(name(item))}<small>${esc(note)}</small></strong><span class="pill ${tone}">${esc(w(label))}</span></button>`;
    });
    return list(rows,products.length?'none':'empty');
  }
  function productList(data){
    products=Array.isArray(data?.products)?data.products:[];categories=Array.isArray(data?.categories)?data.categories:[];
    const chips=[['all','all'],['PUBLISHED','live'],['DRAFT','draft'],['UNPUBLISHED','off']];
    queueMicrotask(()=>hydrate($('shopProductList')));
    return `<div class="shop-tools"><label class="screen-reader" for="shopFind">${esc(w('find'))}</label><input id="shopFind" class="input" type="search" autocomplete="off" placeholder="${esc(w('find'))}" value="${esc(query)}">${button('add','newProduct','primary')}</div>
      <div class="segmented is-chips" role="group">${chips.map(([key,label])=>`<button type="button" data-shop="filter" data-arg="${key}" class="${key===filter?'active':''}" aria-pressed="${key===filter}">${esc(w(label))}</button>`).join('')}</div>
      <div id="shopProductList">${productRows()}</div>
      ${part('tools',`<div class="management-list">${row(w('intake'),'intake',{glyph:'link'})}${row(w('tasks'),'tasks',{glyph:'clock'})}${row(w('laklakSales'),'laklakSales',{glyph:'chart'})}</div>`)}`;
  }
  function redrawList(){const box=$('shopProductList');if(box){box.innerHTML=productRows();hydrate(box);}
    document.querySelectorAll('[data-shop=filter]').forEach(chip=>{const on=chip.dataset.arg===filter;chip.classList.toggle('active',on);chip.setAttribute('aria-pressed',String(on));});}

  // ------------------------------------------------------------ orders
  const early=['inquiry_submitted','quote_pending','quote_ready','expired'];
  function stage(order){
    if(order.quote_prepared)return ['Жавобингиз керак','amber'];
    if(order.to_purchase)return order.procurement_state==='purchasing'?buying.exception:buying.ready_to_purchase;
    if(order.payment_state==='pending_verification')return ['Тўловни текширинг','amber'];
    if(order.order_status==='active')return moving[order.logistics_state]??(order.procurement_state==='purchased'?['Сотиб олинган','gray']:null)??buying[order.procurement_state]??['Жараёнда','gray'];
    return stages[order.order_status]??[w('unknown'),'gray'];
  }
  const short=text=>text.length>64?text.slice(0,62).trimEnd()+'…':text;
  // The two moments an order waits for the owner alone.
  const mine=order=>!!(order.quote_prepared||order.to_purchase);
  const orderRow=order=>{const [label,tone]=stage(order);return `<button type="button" class="management-row shop-order-row" data-shop="order" data-arg="${esc(order.order_ref)}"><strong>${esc(short(order.label||order.order_ref))}<small>${esc(`${order.quantity} ${w('pieces')} · ${date(order.created_at)}`)}</small></strong><span class="pill ${tone}">${esc(label)}</span></button>`;};
  function orderRows(){
    if(orderView==='done'&&!finished)return skeleton('rows');
    const shownOrders=orderView==='done'?finished:orders.filter(order=>early.includes(order.order_status)===(orderView==='requests'));
    return list([...shownOrders].sort((a,b)=>Number(mine(b))-Number(mine(a))).map(orderRow),'noOrders');
  }
  const viewChips=(verb,options,now)=>`<div class="segmented is-chips" role="group">${options.map(([key,label])=>`<button type="button" data-shop="${verb}" data-arg="${key}" class="${key===now?'active':''}" aria-pressed="${key===now}">${esc(w(label))}</button>`).join('')}</div>`;
  function orderList(data){
    orders=Array.isArray(data?.items)?data.items:[];
    return `${viewChips('orderView',[['requests','requests'],['going','going'],['done','done']],orderView)}<div id="shopOrderList">${orderRows()}</div>
      ${part('tools',`<div class="management-list">${row(w('letters'),'letters',{glyph:'mega'})}${row(w('returnsTitle'),'returns',{glyph:'shield'})}${row(w('shipments'),'shipments',{glyph:'box'})}</div>`)}`;
  }
  let rateBack=null,termsBack=null,contract=null,paying=null,payBack=null,returnsBack=null,refundTo=null,methods=[],sellerTerms=null,limit=null,book=null,worked=null;
  const DOCS=['application/pdf',...PHOTO_TYPES],isDoc=picked=>!!picked&&DOCS.includes(picked.type)&&picked.size<=MAX_PHOTO;
  const tick=(id,label,on=false)=>`<label class="management-check"><input type="checkbox" id="${id}" ${on?'checked':''}>${esc(w(label))}</label>`;
  const purchaseAt=()=>'/custom-commerce/purchases/'+encodeURIComponent(order.order.order_ref);
  const dayOf=at=>{const day=new Date(at);return `${day.getFullYear()}-${String(day.getMonth()+1).padStart(2,'0')}-${String(day.getDate()).padStart(2,'0')}`;};
  const dushanbeDay=at=>new Date(at+5*HOUR).toISOString().slice(0,10);
  const utcDay=at=>new Date(at).toISOString().slice(0,10);
  const waitingOrders=data=>(Array.isArray(data?.items)?data.items:[]).filter(mine).map(orderRow);
  const line=(label,shownValue,strong=false)=>`<div class="shop-line${strong?' is-total':''}"><span>${esc(w(label))}</span><strong>${esc(shownValue)}</strong></div>`;
  const signs={CNY:'¥',USD:'$',TJS:'сомони'};
  const inMoney=(amount,currency)=>!Number.isInteger(amount)?w('unknown'):currency==='TJS'?somoni(amount):`${amount/100} ${signs[currency]??currency??''}`;
  const link=(label,href)=>/^https:\/\//.test(href??'')?`<a class="btn soft" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(w(label))}</a>`:'';
  async function readOrder(ref){
    const id=encodeURIComponent(ref),quotes='/custom-commerce/quotes/'+id;
    const [current,past,queue,quoted,issuance,draft,decision,purchases,contract]=await Promise.all([ui.api('/orders?view=active'),ui.api('/orders?view=history'),ui.api('/queue/custom-requests'),
      ui.api('/custom-commerce/quotes?record='+id),ui.api(quotes+'/issuance'),ui.api(quotes+'/draft'),ui.api(quotes+'/decision').catch(error=>{if(error.status===404)return {decision:null};throw error;}),ui.api('/custom-commerce/purchases?record='+id),ui.api('/checkout-terms')]);
    const found=[...current.items,...past.items].find(item=>item.order_ref===ref);
    if(!found)throw new Error('missing');
    return {order:found,request:queue.requests.find(item=>item.public_ref===ref)??null,quoted:quoted.items[0]??null,issuance:issuance.issuance,draft:draft.draft,decision:decision.decision,purchase:purchases.items[0]??null,terms:contract.terms};
  }
  const showOrder=(ref,known=null)=>sheet(w('request'),()=>readOrder(ref),data=>{order=data;return orderSheet(data);},{look:'shop-order',known});
  function quotePart({issuance,draft,quoted,order:item,request,terms}){
    const route=issuance?.routes[0],paid=item.to_purchase||item.payment_state==='verified_paid';
    if(route)return part('quote',`${issuance.routes.length>1?choose('shopRoute','pickup',issuance.routes.map((one,index)=>[String(index),`${one.locality_tj} · ${one.pickup_point_name}`]),'0'):''}<div class="shop-lines">${line('goodsCost',somoni(route.supplier_tjs_minor))}${line('freight',route.freight_mode==='carrier_direct'?w('freightDirect'):somoni(route.freight_tjs_minor))}${line('serviceFee',somoni(draft?.service_fee_minor))}${line('total',somoni(draft?.tentative_total_minor),true)}</div>`);
    if(quoted?.quote_status&&quoted.quote_status!=='superseded')return part('quote',`<div class="shop-lines">${line('serviceFee',somoni(quoted.service_fee_tjs_minor))}${line(paid?'totalPaid':'total',somoni(quoted.total_minor),true)}${quoted.expires_at&&!paid?line('validTill',date(quoted.expires_at)):''}</div>${quoted.quote_status==='accepted'?button('payment','payment','soft','order:'+item.order_ref):''}`);
    if(!early.includes(item.order_status))return '';
    // Without the reviewed terms nothing else about the price matters yet.
    if(terms?.state!=='active')return part('quote',`<p class="source-note">${esc(w('termsMissing'))}</p>${button('addTerms','terms','soft','order')}`);
    const reason=issuance?.pricing_unconfirmed?'rateMissing':issuance?.source_review&&issuance.has_amounts?'customerNotReady':'';
    const actions=[reason==='rateMissing'?button('rate','rate','soft','order'):'',draft?button('editDraft','editQuoteDraft','soft'):'',draft?.draft_revision>0?button('prepareSource','prepSource','soft'):'',request?.sourcing==='not_available'?button('startSearch','startSourcing','soft'):''].filter(Boolean).join('');
    return part('quote',`<p class="source-note">${esc(w(reason||'quoteWaits'))}</p>${actions?`<div class="shop-buttons">${actions}</div>`:''}`);
  }
  function purchasePart(item){
    if(!item)return '';
    const limit=item.agreed_minor??item.approved_ceiling_minor,money=item.agreed_currency??item.approved_currency,done=item.attempt_status==='confirmed_purchased';
    return part('buy',`<div class="shop-lines">${line('from',item.supplier_platform||w('unknown'))}${line('exact',item.exact_variant_spec||w('unknown'))}${line('count',String(item.quantity??w('unknown')))}${Number.isInteger(limit)?line('buyLimit',inMoney(limit,money)):''}${item.actual_cost_minor===null?'':line('bought',inMoney(item.actual_cost_minor,item.actual_currency),true)}${done&&item.price_discrepancy_minor>0?line('over',inMoney(item.price_discrepancy_minor,item.actual_currency)):''}${done&&item.unused_principal_owed_minor>0?line('unused',somoni(item.unused_principal_owed_minor)):''}</div>
      ${item.cancel_asked&&!done?`<p class="alert" role="alert">${esc(w('cancelAsked'))}</p>`:item.attempt_status&&!done?`<p class="source-note">${esc(purchaseStates[item.attempt_status]??w('unknown'))}</p>`:''}${link('openSeller',item.source_url)}`);
  }
  function orderSheet(data){
    const {order:item,request,decision,issuance,purchase}=data,[label,tone]=stage(item),photos=request?.reference_photos??[];
    const body=`<div class="shop-head"><span class="pill ${tone}">${esc(label)}</span></div>
      <p class="shop-request">${esc(item.label||'')}</p><p class="source-note">${esc(`${item.quantity} ${w('pieces')} · ${date(item.created_at)}`)}</p>
      ${photos.length?`<div class="shop-strip">${photos.map(id=>`<button type="button" class="shop-photo-card" data-shop="requestPhoto" data-arg="${esc(id)}" aria-label="${esc(w('photo'))}">${img(id,'is-large')}</button>`).join('')}</div>`:''}
      ${quotePart(data)}${purchasePart(purchase)}
      ${decision?.can_hold&&item.order_status==='quote_ready'?button('withdraw','withdraw'):''}${decision?.can_reject?button('reject','rejectOrder','danger'):''}${problem}`;
    return {title:item.order_ref,body,foot:issuance?.routes.length?button('sendQuote','sendQuote','primary'):purchase?.can_record?button('recordPurchase','recordPurchase','primary'):''};
  }
  const backToOrder=()=>showOrder(order.order.order_ref,order);
  async function orderDone(text){notice(w(text));await showOrder(order.order.order_ref);void ui.refresh();}

  // ------------------------------------------------------------ one product
  const main=product=>product.skus.find(sku=>sku.status==='ACTIVE')??product.skus[0]??null;
  const saleOf=product=>{for(const sku of product.skus)for(const offer of sku.offers)if(offer.channel==='laklak')return {sku,offer};return null;};
  async function readProduct(id){
    const {product}=await ui.api('/products/'+id),sale=saleOf(product);
    const [media,check]=await Promise.all([
      Promise.all(product.skus.map(sku=>ui.api(`/skus/${sku.id}/media`).then(data=>data.media))).then(all=>all.flat()),
      sale&&sale.offer.status!=='PUBLISHED'?ui.api(`/offers/${sale.offer.id}/publish`,{method:'POST',headers:{'Idempotency-Key':crypto.randomUUID().replaceAll('-','')},
        body:{expected_revision:sale.offer.revision,expected_product_revision:product.revision,expected_sku_revision:sale.sku.revision,dry_run:true,dispatch_social:false}})
        .then(data=>data.evaluation,()=>null):null,
    ]);
    return {id,product,media,sale,check};
  }
  function showProduct(id,message='',known=null){
    return sheet(name(products.find(item=>item.id===id)??{}),()=>readProduct(id),data=>{open=data;if(message){notice(message);message='';}return productSheet(data);},{look:'shop-product',known});
  }
  function saleCard({sale,product}){
    if(!sale)return product.skus.length?part('laklak',`<p class="source-note">${esc(w('noSale'))}</p>${button('addSale','editSale','soft')}`):'';
    const {offer}=sale,stock=offer.availability_state==='in_stock'?w('inStock')+(offer.available_qty===null?'':' · '+offer.available_qty):w(offer.availability_state==='out_of_stock'?'outOfStock':'unknown');
    const age=offer.observed_at?`${w('checkedAt')}: ${date(offer.observed_at)} · ${offer.fresh?w('until')+': '+date(offer.expires_at):w('expired')}`:w('stale');
    return part('laklak',`<div class="shop-sale"><strong>${esc(somoni(offer.price_tjs_minor))}</strong><span class="pill ${offer.availability_state==='in_stock'?'green':'amber'}">${esc(stock)}</span></div><p class="source-note">${esc(age)}</p>${button('editPrice','editSale','soft')}`);
  }
  function productSheet(data){
    const {product,media,sale,check}=data,live=product.status==='PUBLISHED'&&product.skus.some(sku=>sku.offers.some(offer=>offer.status==='PUBLISHED')),[label,tone]=status[stateOf(product,live)]??['unknown','gray'];
    const approved=media.filter(item=>item.public_renderable),waiting=media.filter(item=>item.status==='PENDING').length;
    const left=live?`<p class="source-note">${esc(w('onSite'))}</p>`
      :check?.eligible?`<p class="source-note">${esc(w('ready'))}</p>`
      :`<div class="shop-left"><strong>${esc(w('notReady'))}</strong><ul>${(check?.blockers??[...(product.skus.length?[]:['sku_retired']),'missing_price']).map(code=>`<li>${esc(blockers[code]??code)}</li>`).join('')}</ul></div>`;
    const china=product.skus.flatMap(sku=>sku.offers).find(offer=>offer.channel==='china');
    const body=`<div class="shop-head"><span class="pill ${tone}">${esc(w(label))}</span>${live?`<a class="btn soft" href="${esc(ui.origin())}/p/${esc(product.slug)}" target="_blank" rel="noopener noreferrer">${esc(w('seePage'))}</a>`:''}</div>
      <div class="shop-strip">${approved.map(item=>img(item.id,'is-large')).join('')}<button type="button" class="shop-photo is-large" data-shop="photos" aria-label="${esc(w('addPhoto'))}">${icon('plus')}</button></div>
      ${left}${saleCard(data)}${china?part('china',`<div class="shop-sale"><strong>${esc(somoni(china.price_tjs_minor))}</strong></div>`):''}
      <div class="management-list">${row(w('texts'),'texts',{glyph:'book'})}${row(w('photos'),'photos',{glyph:'folder',pill:waiting?String(waiting):'',tone:'amber'})}${row(w('video'),'video',{glyph:'device'})}
        ${row(w('variants'),'variants',{glyph:'sliders',pill:String(product.skus.length)})}${row(w('stock'),'stock',{glyph:'box'})}${row(w('codes'),'codes',{glyph:'link'})}${row(w('sources'),'sources',{glyph:'search'})}</div>${problem}`;
    return {title:name(product),body,foot:sale?.offer.status==='PUBLISHED'?button('unpublish','unpublish','danger'):check?.eligible?button('publish','publish','primary'):''};
  }
  const backToProduct=()=>{if(open)void showProduct(open.id,'',open.product?{id:open.id,product:open.product,media:open.media,sale:open.sale,check:open.check}:null);};
  const form=(title,body,verb,label='save',look='primary',back=backToProduct)=>place(w(title),`<form class="shop-form">${body}${problem}</form>`,button(label,verb,look),back);
  async function done(text){notice(w(text));await showProduct(open.id);void ui.refresh();}

  const textFields=p=>input('shopTitleTj','titleTj',p?.title_tj,'maxlength="160"')+input('shopTitleRu','titleRu',p?.title_ru,'maxlength="160"')
    +choose('shopCategory','category',[['','—'],...categories.map(item=>[item.slug,item.label_tj])],p?.categories?.[0]??'')
    +area('shopTextTj','textTj',p?.description_tj)+area('shopTextRu','textRu',p?.description_ru);
  const saleFields=offer=>input('shopLink','laklakLink',offer?.destination_ref,'type="url" inputmode="url" placeholder="https://laklak.tj/…"')
    +input('shopPrice','price',Number.isInteger(offer?.price_tjs_minor)?String(offer.price_tjs_minor/100):'','inputmode="decimal"')
    +pick('shopStock','availability',[['in_stock','inStock'],['out_of_stock','outOfStock']],offer?.availability_state==='out_of_stock'?'out_of_stock':'in_stock')
    +input('shopQuantity','quantity',offer?.available_qty??'','inputmode="numeric"');
  function readTexts(){
    const body={title_tj:value('shopTitleTj'),title_ru:value('shopTitleRu'),category:value('shopCategory')};
    if(!body.title_tj||!body.title_ru||!body.category)throw Object.assign(new Error('form'),{shopText:w('required')});
    return body;
  }
  // What the owner writes down now is what the owner has just seen.
  function readSale(){
    const price=minor(value('shopPrice')),link=value('shopLink'),quantity=value('shopQuantity'),stock=value('shopStock');
    if(price===null||price<1)throw Object.assign(new Error('form'),{shopText:w('badPrice')});
    if(!/^https:\/\/([a-z0-9-]+\.)*laklak\.tj\//i.test(link))throw Object.assign(new Error('form'),{shopText:w('badLink')});
    const seen=Date.now()-60000;
    return {price_tjs_minor:price,destination_ref:link,availability_state:stock,available_qty:stock==='out_of_stock'?0:/^\d{1,6}$/.test(quantity)?Number(quantity):null,
      observed_at:new Date(seen).toISOString(),expires_at:new Date(seen+72*HOUR).toISOString()};
  }
  async function saveSale(sku,offer,facts){
    let target=offer;
    if(!target){const {offer_id}=await write('/offers',{sku_id:sku,channel:'laklak'});target={id:offer_id,revision:1};}
    await write('/offers/'+target.id,{expected_revision:target.revision,...facts});
  }
  const sure=label=>`<label class="management-check"><input type="checkbox" id="shopSure">${esc(w(label))}</label>`;
  const moment=()=>new Date(Date.now()-60000).toISOString();
  async function parcelProof(kind='delivery_proof'){
    const chosen=$('shopParcelDoc')?.files?.[0];
    if(!chosen||!$('shopSure').checked||chosen.size>MAX_PHOTO)throw Object.assign(new Error('form'),{shopText:w('needProof')});
    return upload(kind,chosen,fileKey(chosen,kind));
  }
  async function decide(decision,reason_code,text){
    const {order:item,decision:now}=order;
    await write(`/custom-commerce/quotes/${encodeURIComponent(item.order_ref)}/decision`,{expected_order_revision:now.order_revision,expected_quote_revision:now.quote_revision,decision,reason_code});
    await orderDone(text);
  }
  const latin={а:'a',б:'b',в:'v',г:'g',ғ:'g',д:'d',е:'e',ё:'yo',ж:'j',з:'z',и:'i',ӣ:'i',й:'y',к:'k',қ:'q',л:'l',м:'m',н:'n',о:'o',п:'p',р:'r',с:'s',т:'t',у:'u',ӯ:'u',ф:'f',х:'kh',ҳ:'h',ц:'ts',ч:'ch',ҷ:'j',ш:'sh',щ:'sch',ы:'y',э:'e',ю:'yu',я:'ya'};
  const slug=title=>(([...title.toLowerCase()].map(ch=>latin[ch]??ch).join('').replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,60).replace(/-+$/,'')||'tovar')+'-'+crypto.randomUUID().slice(0,4));

  // What the owner sees in the bank is Dushanbe time, wherever the phone is.
  const bankTime=at=>new Date(at+5*HOUR).toISOString().slice(0,16);
  // The field knows minutes: the running minute means now, the same now on a second press.
  const fromBank=text=>{if(!/^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(text))return null;
    const start=Date.parse(text+':00+05:00'),id='minute'+text;
    if(Date.now()-start>=0&&Date.now()-start<60000&&!attempts.has(id))attempts.set(id,new Date().toISOString());
    return attempts.get(id)??new Date(start).toISOString();};
  const bankRef=()=>{const text=value('shopBankRef');if(text&&!/^[A-Za-z0-9._ /:-]{4,120}$/.test(text))throw Object.assign(new Error('form'),{shopText:w('badRef')});return text;};
  const bankFields=(proof,time)=>file('shopBankDoc',proof,DOCS.join(','))+input('shopBankRef','bankRef','','maxlength="120" autocomplete="off" autocapitalize="characters"')+input('shopBankTime',time,'',`type="datetime-local" max="${bankTime(Date.now())}"`);
  // A refusal of what was typed keeps the form open and says what is wrong.
  const unless=(text,task)=>task.catch(error=>{if(error?.message==='state_conflict')throw Object.assign(new Error('form'),{shopText:w(text)});throw error;});
  const at=suffix=>'•••• '+suffix;
  // What the Shop will do with this sum, before Face ID.
  function forecast(){
    const box=$('shopForecast');if(!box||!paying)return;
    const amount=minor(value('shopBankSum')),time=fromBank(value('shopBankTime')),rest=paying.remaining_minor;
    box.textContent=!amount?'':paying.refund_approved||!rest?`${somoni(amount)} ${w('extraBack')}`
      :paying.payment_state==='expired_unpaid'||time&&Date.parse(time)>=Date.parse(paying.expires_at)?w('tooLate')
      :amount<rest?`${somoni(rest-amount)} ${w('stillShort')}`:w('wholeSum')+(amount>rest?` ${somoni(amount-rest)} ${w('extraBack')}`:'');
  }
  const debtRow=item=>row(somoni(item.amount_minor),'payback',{arg:item.id,glyph:'wallet',note:`${w(item.kind==='extra_payment'?'extraPayment':'unusedLeft')} · ${item.order_ref}`});
  const readMoneyBack=()=>ui.api('/custom-commerce/money-back');
  const entryRow=item=>`<div class="management-row"><strong>${esc(entries[item.category]??w('unknown'))}<small>${esc(date(item.effective_at))}</small></strong><span class="shop-sum ${item.amount_minor<0?'is-out':''}">${esc(item.amount_minor===null?w('proofMissing'):(item.amount_minor>0?'+':'−')+somoni(Math.abs(item.amount_minor)))}</span></div>`;
  const readLedger=(arg,offset=0)=>{const [days,filter]=arg.split(':');return ui.api(`/finance/shop-ledger?days=${days}&currency=TJS&filter=${filter}&offset=${offset}`);};
  const percent=text=>/^\d{1,2}([.,]\d{1,2})?$/.test(text)?Math.round(Number(text.replace(',','.'))*100):null;

  const verbs={
    filter:arg=>{filter=arg;redrawList();},
    product:arg=>showProduct(arg),
    retry:()=>retry?.(),
    back:()=>step?.(),
    newProduct:()=>{open=null;reopen=null;form('add',`${file('shopPhoto','photo',PHOTO_TYPES.join(','))}${textFields(null)}${saleFields(null)}<p class="source-note">${esc(w('priceNote'))}</p>`,'createProduct','save','primary',null);},
    createProduct:(_,control)=>run(control,async step=>{
      // Nothing is sent until the whole form is right.
      const texts=readTexts(),photo=photoFile('shopPhoto'),facts=value('shopPrice')||value('shopLink')?readSale():null;
      const titles={tj:texts.title_tj,ru:texts.title_ru};
      if(made?.title!==texts.title_ru)made={title:texts.title_ru,slug:slug(texts.title_ru)};
      const {product_id:id}=await write('/products',{slug:made.slug,title_tj:texts.title_tj,title_ru:texts.title_ru,categories:[texts.category],
        ...(value('shopTextTj')?{description_tj:value('shopTextTj')}:{}),...(value('shopTextRu')?{description_ru:value('shopTextRu')}:{})});
      open={id};made=null;
      // The draft exists from here on. If a later step fails, the product opens
      // and says what is left.
      let outcome='saved';
      try{
        const {sku_id}=await write(`/products/${id}/variants`,{attributes:{},pack_qty:1});
        if(facts)await saveSale(sku_id,null,facts);
        if(photo)await ownPhoto(sku_id,photo,titles,step);
      }catch(error){if(error?.message==='stale')throw error;outcome='failed';}
      await done(outcome);
    }),
    texts:()=>form('texts',textFields(open.product),'saveTexts'),
    saveTexts:(_,control)=>run(control,async()=>{
      const texts=readTexts(),{product}=open;
      await write('/products/'+product.id,{expected_revision:product.revision,title_tj:texts.title_tj,title_ru:texts.title_ru,description_tj:value('shopTextTj')||null,description_ru:value('shopTextRu')||null,
        categories:[texts.category,...product.categories.slice(1).filter(item=>item!==texts.category)]});
      await done('saved');
    }),
    editSale:()=>form('editPrice',saleFields(open.sale?.offer)+`<p class="source-note">${esc(w('priceNote'))}</p>`,'saveSale'),
    saveSale:(_,control)=>run(control,async()=>{const facts=readSale();await saveSale(open.sale?.sku.id??main(open.product).id,open.sale?.offer??null,facts);await done('saved');}),
    publish:(_,control)=>run(control,async()=>{
      const {product,sale}=open,body={expected_revision:sale.offer.revision,expected_product_revision:product.revision,expected_sku_revision:sale.sku.revision,dispatch_social:false};
      await write(`/offers/${sale.offer.id}/publish`,body,{action:'offer.publish_website',target:sale.offer.id});await done('published');
    }),
    unpublish:()=>form('unpublish',`<p>${esc(w('unpublishAsk'))}</p>`,'unpublishNow','unpublish','danger'),
    unpublishNow:(_,control)=>run(control,async()=>{
      const {offer}=open.sale;await write('/offers/'+offer.id,{expected_revision:offer.revision,status:'UNPUBLISHED'},{action:'offer.set_status',target:offer.id});await done('unpublished');
    }),

    // ---------------------------------------------------------- buying
    recordPurchase:()=>{const item=order.purchase,held=item.attempt_status==='outcome_unknown';
      form('recordPurchase',`<div class="shop-lines">${line('exact',item.exact_variant_spec||w('unknown'))}${line('count',`${item.quantity} ${w('pieces')}`)}${line('buyLimit',inMoney(item.agreed_minor,item.agreed_currency))}</div>
        ${input('shopSupplierOrder','supplierOrder','','maxlength="120" autocomplete="off"')}${field('shopPaid',`${w('paidSum')}, ${signs[item.agreed_currency]??item.agreed_currency}`,'<input id="shopPaid" class="input" inputmode="decimal" autocomplete="off">')}
        ${input('shopBoughtOn','boughtOn',dayOf(Date.now()),`type="date" max="${dayOf(Date.now())}"`)}${file('shopPurchaseDoc','purchaseProof',PHOTO_TYPES.join(','))}
        ${held?button('notBought','notBought'):button('purchaseUnclear','holdPurchase')}`,'savePurchase','save','primary',backToOrder);},
    savePurchase:(_,control)=>run(control,async()=>{
      const item=order.purchase,paid=minor(value('shopPaid')),number=value('shopSupplierOrder'),chosen=$('shopPurchaseDoc')?.files?.[0],day=value('shopBoughtOn');
      if(!paid||number.length<2||!chosen||!PHOTO_TYPES.includes(chosen.type)||chosen.size>MAX_PHOTO||!day)throw Object.assign(new Error('form'),{shopText:w('badPurchase')});
      const evidence_ref=await upload('supplier_document',chosen,fileKey(chosen,'purchase'));
      // Today means now; another day means its noon.
      order.boughtAt??={};const purchased_at=order.boughtAt[day]??=day===dayOf(Date.now())?moment():new Date(day+'T12:00:00').toISOString();
      const target=order.order.order_ref,body={result:'purchased',expected_order_revision:item.order_revision,supplier_order:number,paid_minor:paid,purchased_at,evidence_ref};
      await write(purchaseAt(),body,{action:'order.record_purchase',target,exact:true});await orderDone('purchaseRecorded');}),
    holdPurchase:(_,control)=>run(control,async()=>{await write(purchaseAt(),{result:'unknown',expected_order_revision:order.purchase.order_revision});await orderDone('purchaseHeld');}),
    notBought:(_,control)=>run(control,async()=>{await write(purchaseAt(),{result:'not_purchased',expected_order_revision:order.purchase.order_revision});await orderDone('purchaseOpen');}),

    // ---------------------------------------------------------- contract terms
    terms:arg=>{if(arg!==undefined)termsBack=arg==='order'?backToOrder:null;
      // Said only when the Shop says it: a missing answer is neither yes nor no.
      const known=(answer,label,yes,no)=>typeof answer==='boolean'?line(label,w(answer?yes:no)):'';
      return sheet(w('terms'),()=>ui.api('/checkout-terms'),({terms})=>{contract=terms;
        if(!terms)return {body:`<p class="source-note">${esc(w('termsNone'))}</p>`,foot:button('addTerms','editTerms','primary')};
        const [label,tone]={active:['termsLive','green'],expired:['termsOver','amber'],ended:['termsEnded','gray']}[terms.state];
        return {body:`<div class="shop-head"><span class="pill ${tone}">${esc(w(label))}</span></div>
          <div class="shop-lines">${line('seller',terms.seller_legal_name)}${known(terms.reviewed_by_scholar_and_lawyer,'review','reviewDone','reviewNone')}${known(terms.seller_document,'sellerDoc','proofGiven','proofNone')}${line('until',date(terms.valid_until))}${line('collects',w(terms.payment_collection_approved?'yes':'no'))}${line('carriesFreight',w(terms.entrusted_freight_approved?'yes':'no'))}</div>
          ${part('termsTj',`<p class="shop-request">${esc(terms.terms_tj)}</p>`)}${part('termsRu',`<p class="shop-request">${esc(terms.terms_ru)}</p>`)}${terms.state==='active'?button('endTerms','endTerms','danger'):''}`,foot:button('newTerms','editTerms','primary')};
      },{back:termsBack});},
    editTerms:()=>form(contract?'newTerms':'addTerms',`${input('shopSeller','seller',contract?.seller_legal_name,'maxlength="160"')}${area('shopTermsTj','termsTj',contract?.terms_tj,10000)}${area('shopTermsRu','termsRu',contract?.terms_ru,10000)}
      ${file('shopTermsDoc','termsDoc',DOCS.join(','))}${file('shopSellerDoc','sellerDocIfAny',DOCS.join(','))}${input('shopTermsUntil','termsUntil','',`type="date" min="${dayOf(Date.now()+24*HOUR)}"`)}
      ${tick('shopCollects','collects',contract?.payment_collection_approved)}${tick('shopFreight','carriesFreight',contract?.entrusted_freight_approved)}${tick('shopSure','wereReviewed')}<p class="source-note">${esc(w('reviewHint'))}</p>${contract?.state==='active'?`<p class="source-note">${esc(w('termsNote'))}</p>`:''}`,'saveTerms','save','primary',()=>verbs.terms()),
    saveTerms:(_,control)=>run(control,async()=>{
      const chosen=$('shopTermsDoc')?.files?.[0],own=$('shopSellerDoc')?.files?.[0],reviewed=$('shopSure').checked,day=value('shopTermsUntil'),seller_legal_name=value('shopSeller'),terms_tj=value('shopTermsTj'),terms_ru=value('shopTermsRu');
      if(seller_legal_name.length<2||!terms_tj||!terms_ru||!isDoc(chosen)||own&&!isDoc(own)||!day)throw Object.assign(new Error('form'),{shopText:w('badTerms')});
      // Only a real conclusion is called one; otherwise the document is the text's own. The Shop keeps one document
      // for each version, so the same file chosen again for the next one is sent again.
      const basis=await upload('supplier_document',chosen,fileKey(chosen,'terms'+(contract?.version??0))),seller_evidence_ref=own?await upload('supplier_document',own,fileKey(own,'seller')):null;
      const body={expected_version:contract?.version??0,seller_legal_name,terms_tj,terms_ru,...(reviewed?{review_evidence_ref:basis}:{terms_evidence_ref:basis}),seller_evidence_ref,payment_collection_approved:$('shopCollects').checked,
        entrusted_freight_approved:$('shopFreight').checked,valid_until:new Date(day+'T23:59:00').toISOString(),reviewed_by_scholar_and_lawyer:reviewed};
      await write('/checkout-terms',body,{action:'checkout_terms.record',target:'shop-checkout-terms',exact:true});notice(w('termsSaved'));await verbs.terms();}),
    endTerms:()=>form('endTerms',`<p>${esc(w('endTermsAsk'))}</p>`,'endTermsNow','endTerms','danger',()=>verbs.terms()),
    endTermsNow:(_,control)=>run(control,async()=>{await write('/checkout-terms/end',{expected_version:contract.version},{action:'checkout_terms.end',target:'shop-checkout-terms',exact:true});notice(w('termsStopped'));await verbs.terms();}),

    // ---------------------------------------------------------- exchange rate
    rate:arg=>{if(arg!==undefined)rateBack=arg==='order'?backToOrder:null;
      return sheet(w('rate'),()=>ui.api('/finance/rates'),({rates})=>{
        // The Shop reads the banks itself; the form is for a day without them.
        const byBank=item=>Boolean(item.bank)&&Date.now()-Date.parse(item.observed_at)<864e5;
        const shown=rates.map(item=>{const old=Date.parse(item.expires_at)<=Date.now(),from={alif:'bankAlif',dc:'bankDc'}[item.bank];
          return `<div class="management-row"><strong>${esc(w(item.currency==='CNY'?'yuan':'dollar'))}<small>${esc(from?`${w(from)} · ${date(item.observed_at)}`:`${old?w('expired'):w('until')}: ${date(item.expires_at)}`)}</small></strong><span class="pill ${old||(item.bank&&!byBank(item))?'amber':'green'}">${esc(`${item.rate_micros/1e6} ${signs.TJS}`)}</span></div>`;});
        if(rates.some(item=>item.currency==='CNY'&&byBank(item)))return {body:`${list(shown,'noRate')}<p class="source-note">${esc(w('rateAuto'))}</p>`,foot:''};
        return `${list(shown,'noRate')}<form class="shop-form">${pick('shopRateOf','currency',[['CNY','yuan'],['USD','dollar']],'CNY')}${input('shopRate','rateOf','','inputmode="decimal" autocomplete="off"')}${file('shopRateDoc','rateProof',PHOTO_TYPES.join(','))}<p class="source-note">${esc(w('rateHint'))}</p>${problem}</form>`;
      },{back:rateBack,foot:button('save','saveRate','primary')});},
    saveRate:(_,control)=>run(control,async()=>{
      const text=value('shopRate').replace(',','.'),chosen=$('shopRateDoc')?.files?.[0],rate_micros=/^\d{1,3}(\.\d{1,6})?$/.test(text)?Math.round(Number(text)*1e6):0;
      if(rate_micros<10000||!chosen||!PHOTO_TYPES.includes(chosen.type)||chosen.size>MAX_PHOTO)throw Object.assign(new Error('form'),{shopText:w('badRate')});
      const evidence_ref=await upload('supplier_document',chosen,fileKey(chosen,'rate')),id='rate'+evidence_ref;
      if(!attempts.has(id))attempts.set(id,moment());
      await write('/finance/rates',{currency:value('shopRateOf'),rate_micros,evidence_ref,observed_at:attempts.get(id)});notice(w('rateSaved'));await verbs.rate();}),

    // ---------------------------------------------------------- photos
    photos:()=>sheet(w('photos'),()=>readProduct(open.id),data=>{open=data;
      const kind=item=>item.public_renderable?['approved','green']:item.status==='PENDING'?['waitingPhoto','amber']:['hiddenPhoto','gray'];
      const cards=data.media.filter(item=>item.status!=='RETIRED').map(item=>{const [label,tone]=kind(item);
        return `<button type="button" class="shop-photo-card" data-shop="photo" data-arg="${esc(item.id)}">${img(item.public_renderable?item.id:item.evidence_id,'is-large')}<span class="pill ${tone}">${esc(w(label))}</span></button>`;});
      return `${cards.length?`<div class="shop-photos">${cards.join('')}</div>`:`<p class="source-note">${esc(w('noPhotos'))}</p>`}${data.product.skus.length?`<form class="shop-form">${file('shopPhoto','addPhoto',PHOTO_TYPES.join(','))}</form>`:''}${problem}`;
    },{back:backToProduct,foot:button('addPhoto','addPhoto','primary')}),
    addPhoto:(_,control)=>run(control,async step=>{const photo=photoFile('shopPhoto');if(!photo)throw Object.assign(new Error('form'),{shopText:w('badPhoto')});
      await ownPhoto(main(open.product).id,photo,{tj:open.product.title_tj,ru:open.product.title_ru},step);notice(w('saved'));await verbs.photos();void ui.refresh();}),
    photo:arg=>{const item=open.media.find(one=>one.id===arg);if(!item)return;open.photo=item;
      const live=item.public_renderable;
      form('photo',`${img(live?item.id:item.evidence_id,'is-full')}${live?'':pick('shopRights','whose',[['VERIFIED_OWNED','mine'],['VERIFIED_SUPPLIER_LICENSE','licensed']],'VERIFIED_OWNED')}`,live?'hidePhoto':'approvePhoto',live?'removePhoto':'approve',live?'danger':'primary',()=>verbs.photos());
      if(!live&&item.status==='PENDING')$('drawerFoot').insertAdjacentHTML('afterbegin',button('removePhoto','hidePhoto'));
      hydrate($('drawerContent'));},
    approvePhoto:(_,control)=>run(control,async step=>{const item=open.photo;step(w('photoBusy'));
      const {blob:original}=await picture(item.evidence_id),key=attempts.get('square'+item.id)||crypto.randomUUID().replaceAll('-','');attempts.set('square'+item.id,key);
      const square_evidence_id=await upload('listing_capture',await square(original),key);
      await write(`/media/${item.id}/review`,{expected_revision:item.revision,rights_state:value('shopRights'),accuracy_state:'APPROVED',accuracy_blocker:null,alt_tj:item.alt_tj||open.product.title_tj,alt_ru:item.alt_ru||open.product.title_ru,square_evidence_id});
      attempts.delete('square'+item.id);notice(w('approved'));await verbs.photos();void ui.refresh();}),
    hidePhoto:(_,control)=>run(control,async()=>{const item=open.photo;
      await write(`/media/${item.id}/review`,{expected_revision:item.revision,rights_state:item.rights_state,accuracy_state:'MISMATCHED',accuracy_blocker:'spec_mismatch'});notice(w('removed'));await verbs.photos();void ui.refresh();}),

    // ---------------------------------------------------------- video
    video:()=>sheet(w('video'),()=>ui.api(`/products/${open.id}/video`),data=>{open.video=data;
      const card=(item,label,tone)=>item?`<div class="shop-video"><video controls playsinline preload="none" data-shop-video="${esc(item.id)}"></video><div class="shop-head"><span class="pill ${tone}">${esc(w(label))}</span><span class="source-note">${esc(item.duration_seconds)} с</span>${button('removeVideo','removeVideo','',item.id)}</div></div>`:'';
      const review=data.waiting?pick('shopVideoRights','whose',[['VERIFIED_OWNED','mine'],['VERIFIED_SUPPLIER_LICENSE','licensed']],'VERIFIED_OWNED')
        +pick('shopVideoLanguage','language',[['tj','TJ'],['ru','RU'],['uz','UZ']],data.waiting.languages[0]??'tj')
        +choose('shopVideoLevel','level',[['','—'],...[1,2,3,4,5,6].map(level=>['hsk'+level,'HSK '+level])],data.learning_tags.find(tag=>/^hsk/.test(tag))??''):'';
      queueMicrotask(()=>document.querySelectorAll('[data-shop-video]').forEach(node=>node.addEventListener('play',()=>{if(!node.src)void ui.api(`/videos/${node.dataset.shopVideo}/file`,{as:'blob'}).then(blob=>{node.src=URL.createObjectURL(blob);void node.play();},()=>notice(w('loadFailed')));},{once:true})));
      return {body:`<form class="shop-form">${card(data.approved,'videoLive','green')}${card(data.waiting,'videoWaiting','amber')}${review}${data.approved||data.waiting?'':`<p class="source-note">${esc(w('noVideo'))}</p>`}
        ${data.waiting?'':file('shopVideo','addVideo','video/mp4')+`<p class="form-hint">${esc(w('videoHint'))}</p>`}${problem}</form>`,foot:data.waiting?button('approve','approveVideo','primary'):button('addVideo','addVideo','primary')};
    },{back:backToProduct}),
    addVideo:(_,control)=>run(control,async step=>{const chosen=$('shopVideo')?.files?.[0];if(!chosen||chosen.type!=='video/mp4')throw Object.assign(new Error('form'),{shopText:videoErrors.not_mp4});
      step(w('videoSending'));const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',await chosen.arrayBuffer()));
      const answer=await ui.api(`/products/${open.id}/video`,{method:'POST',blob:chosen,headers:{'Idempotency-Key':crypto.randomUUID().replaceAll('-',''),'Content-Digest':`sha-256=:${btoa(String.fromCharCode(...digest))}:`}});
      if(answer.rejected)throw Object.assign(new Error('video'),{shopText:videoErrors[answer.rejected]??w('failed')});
      await verbs.video();}),
    approveVideo:(_,control)=>run(control,async()=>{const {waiting,product_revision,learning_tags}=open.video,level=value('shopVideoLevel');
      await write(`/videos/${waiting.id}/review`,{expected_revision:waiting.revision,expected_product_revision:product_revision,rights_state:value('shopVideoRights'),languages:[value('shopVideoLanguage')],
        learning_tags:[...(level?[level]:[]),...learning_tags.filter(tag=>!/^hsk/.test(tag))]});notice(w('approved'));await verbs.video();}),
    removeVideo:(arg,control)=>run(control,async()=>{const item=[open.video.approved,open.video.waiting].find(one=>one?.id===arg);await write(`/videos/${arg}/retire`,{expected_revision:item.revision});notice(w('removed'));await verbs.video();}),

    // ---------------------------------------------------------- variants
    variants:()=>{const title=sku=>Object.values(sku.attributes).join(' · ')||w('onlyVariant');
      form('variants',list(open.product.skus.map(sku=>`<div class="management-row"><strong>${esc(title(sku))}<small>${esc(w('pack'))}: ${sku.pack_qty}${sku.barcode?' · '+esc(sku.barcode):''}</small></strong></div>`),'onlyVariant')
        +`<h3>${esc(w('addVariant'))}</h3>`+['color','size','model','edition'].map(key=>input('shopVariant-'+key,key,'','maxlength="64"')).join('')+input('shopPack','pack','1','inputmode="numeric"')+input('shopBarcode','barcode','','inputmode="numeric" maxlength="14"'),'addVariant','addVariant');},
    addVariant:(_,control)=>run(control,async()=>{const pack=Number(value('shopPack')),barcode=value('shopBarcode');
      const attributes=Object.fromEntries(['color','size','model','edition'].map(key=>[key,value('shopVariant-'+key)]).filter(([,text])=>text));
      const answer=await write(`/products/${open.id}/variants`,{attributes,pack_qty:pack,...(barcode?{barcode}:{})}).catch(error=>{throw error.status===409?Object.assign(new Error('variant'),{shopText:w('variantUnclear')}):error;});await done(answer.outcome==='matched'?'exists':'saved');}),

    // ---------------------------------------------------------- own stock
    stock:()=>sheet(w('stock'),()=>ui.api(`/skus/${main(open.product)?.id}/stock-ledger`),data=>{open.lots=data.freeze_candidates??[];
      const counts=['sellable','reserved','damaged','disputed_frozen'].filter(key=>Number.isInteger(data.counts[key])).map(key=>`<div class="metric"><div class="metric-top">${esc(w({sellable:'ownStock',reserved:'reserved',damaged:'damaged',disputed_frozen:'frozen'}[key]))}</div><div class="metric-value">${data.counts[key]}</div></div>`).join('');
      return `<div class="grid metrics shop-metrics">${counts}</div>${list(data.movements.map(item=>`<div class="management-row"><strong>${esc(date(item.occurred_at))}<small>${esc(moves[item.kind]??item.kind)}</small></strong><span class="pill">${item.qty}</span></div>`),'noMoves')}${open.lots.length?button('freeze','freeze','soft'):''}`;
    },{back:backToProduct,foot:button('receive','receive','primary')}),
    freeze:()=>form('freeze',choose('shopLot','freezeLot',open.lots.map(lot=>[lot.id,`${w('count')}: ${lot.quantity}`]))+file('shopFreezeDoc','freezeDoc',PHOTO_TYPES.join(','))+`<label class="management-check"><input type="checkbox" id="shopFreezeSure">${esc(w('confirmFreeze'))}</label>`,'freezeNow','freeze','danger',()=>verbs.stock()),
    freezeNow:(_,control)=>run(control,async()=>{const lot=open.lots.find(item=>item.id===value('shopLot')),proof=photoFile('shopFreezeDoc');
      if(!lot||!proof||!$('shopFreezeSure').checked)throw Object.assign(new Error('form'),{shopText:w('freezeNeeds')});
      const evidence_ref=await upload('delivery_proof',proof,fileKey(proof,'freeze'));
      await write(`/skus/${main(open.product).id}/stock-ledger/${lot.id}/freeze`,{expected_revision:lot.revision,evidence_ref,confirmed_disputed_custody:true});notice(w('saved'));await verbs.stock();}),
    receive:()=>form('receive',file('shopTitleDoc','titleDoc',[...PHOTO_TYPES,'application/pdf'].join(','))+file('shopCustodyDoc','custodyDoc',[...PHOTO_TYPES,'application/pdf'].join(','))+input('shopReceived','count','','inputmode="numeric"')
      +input('shopUnitCost','unitCost','','inputmode="decimal"')+pick('shopUnitCurrency','currency',[['TJS','TJS'],['CNY','CNY'],['USD','USD']],'TJS')+`<label class="management-check"><input type="checkbox" id="shopHave">${esc(w('confirmStock'))}</label>`,'receiveNow','receive','primary',()=>verbs.stock()),
    receiveNow:(_,control)=>run(control,async()=>{const title=$('shopTitleDoc').files[0],custody=$('shopCustodyDoc').files[0],quantity=Number(value('shopReceived')),cost=minor(value('shopUnitCost'));
      if(!title||!custody||!Number.isInteger(quantity)||quantity<1||!cost||!$('shopHave').checked)throw Object.assign(new Error('form'),{shopText:w('needDocs')});
      const [title_evidence,custody_evidence]=await Promise.all([upload('supplier_document',title,fileKey(title,'title')),upload('delivery_proof',custody,fileKey(custody,'custody'))]);
      await write(`/skus/${main(open.product).id}/stock-ledger/intake`,{title_evidence,custody_evidence,quantity,unit_cost_minor:cost,currency:value('shopUnitCurrency'),intake_at:new Date(Date.now()-60000).toISOString(),confirmed_shop_title_and_actual_sellable_custody:true});
      notice(w('saved'));await verbs.stock();}),

    // ---------------------------------------------------------- QR codes
    codes:()=>sheet(w('codes'),()=>ui.api('/links?product='+open.id),data=>{open.links=data.links;
      return list(data.links.map(link=>`<div class="management-row shop-code"><strong>/q/${esc(link.slug)}<small>${esc(w(link.state==='ACTIVE'?'codeActive':'codePaused'))}</small></strong><div class="shop-buttons">${button('copy','copyCode','soft',link.slug)}${link.productPrintAvailable?button('printFront','printCode','',link.id+':front')+button('printBack','printCode','',link.id+':back'):''}${button(link.state==='ACTIVE'?'pause':'resume','pauseCode','',link.id)}</div></div>`),'noCodes')+problem;
    },{back:backToProduct,foot:button('newCode','newCode','primary')}),
    newCode:(_,control)=>run(control,async()=>{await ui.api('/links',{method:'POST',body:{slug:open.product.slug.slice(0,40).replace(/-+$/,'')+'-'+crypto.randomUUID().slice(0,4),target_kind:'product',product_id:open.id,destination:'/p/'+open.product.slug}});notice(w('saved'));await verbs.codes();}),
    copyCode:arg=>navigator.clipboard.writeText(`${ui.origin()}/q/${arg}`).then(()=>notice(w('copied')),()=>notice(`${ui.origin()}/q/${arg}`)),
    printCode:(arg,control)=>run(control,async()=>{const [id,side]=arg.split(':'),url=URL.createObjectURL(await ui.api(`/links/${id}/product-print?product=${open.id}&side=${side}`,{as:'blob'}));
      const link=document.createElement('a');link.href=url;link.download=`qr-${side}.svg`;link.click();setTimeout(()=>URL.revokeObjectURL(url),60000);}),
    pauseCode:(arg,control)=>run(control,async()=>{const link=open.links.find(item=>item.id===arg);await ui.api('/links/'+arg,{method:'PATCH',body:{expected_revision:link.revision,state:link.state==='ACTIVE'?'PAUSED':'ACTIVE'}});await verbs.codes();}),

    // ---------------------------------------------------------- supplier sources
    sources:()=>{const all=open.product.skus.flatMap(sku=>sku.sources);
      form('sources',list(all.map(item=>{const saved=item.monitor_interval_hours?String(item.monitor_interval_hours):'0';
        return `<div class="management-row shop-source"><strong>${esc(item.provider)}<small>${esc(item.price_minor===null?w('noPrice'):(item.price_minor/100)+' '+(item.currency??''))} · ${esc(item.observed_at?date(item.observed_at):w('stale'))}</small></strong>${ui.segmented('shopWatch-'+item.id,[['0',w('never')],['24',w('every24')],['12',w('every12')]],saved)}</div>`;}),'noSources'),'checkNow','checkNow',all.length?'primary':'soft');
      if(!all.length)$('drawerFoot').hidden=true;
      for(const item of all)$('shopWatch-'+item.id)?.addEventListener('change',event=>{const hours=Number(event.target.value)||null;
        write(`/sources/${item.id}/monitor`,{expected_revision:item.revision,monitor_interval_hours:hours}).then(answer=>{item.revision=answer.revision??item.revision+1;item.monitor_interval_hours=hours;notice(w('saved'));},error=>{say(why(error));const prev=item.monitor_interval_hours?String(item.monitor_interval_hours):'0';event.target.value=prev;event.target.closest('[data-segmented]')?.querySelectorAll('[data-segment-value]').forEach(btn=>{const on=btn.dataset.segmentValue===prev;btn.classList.toggle('active',on);btn.setAttribute('aria-pressed',String(on));});});});},
    checkNow:(_,control)=>run(control,async()=>{for(const sku of open.product.skus)await write('/sources/schedule-checks',{sku_id:sku.id});notice(w('queued'));}),

    // ---------------------------------------------------------- orders
    orderView:arg=>{orderView=arg;const box=$('shopOrderList');if(!box)return;box.innerHTML=orderRows();
      document.querySelectorAll('[data-shop=orderView]').forEach(chip=>{const on=chip.dataset.arg===arg;chip.classList.toggle('active',on);chip.setAttribute('aria-pressed',String(on));});
      if(arg==='done'){const at=life;void ui.api('/orders?view=history').then(data=>{if(at!==life)return;finished=data.items;if(orderView==='done'&&$('shopOrderList'))$('shopOrderList').innerHTML=orderRows();},()=>{if(at===life&&orderView==='done'&&$('shopOrderList'))$('shopOrderList').innerHTML=`<p class="alert" role="alert">${esc(w('loadFailed'))}</p>`;});}},
    order:arg=>showOrder(arg),
    requestPhoto:arg=>{place(w('photo'),`<div class="shop-page">${img(arg,'is-full')}</div>`,'',backToOrder);hydrate($('drawerContent'));},
    sendQuote:(_,control)=>run(control,async()=>{const {issuance}=order,ref=order.order.order_ref,route=issuance.routes[Number(value('shopRoute')||0)];
      await write(`/custom-commerce/quotes/${encodeURIComponent(ref)}/issuance`,{expected_order_revision:issuance.order_revision,expected_draft_revision:issuance.draft_revision,expected_quote_revision:issuance.quote_revision,source_review:issuance.source_review,
        policy_version:route.policy_version,coverage_id:route.coverage_id,coverage_revision:route.coverage_revision,carrier_version:route.carrier_version,delivery_locality_id:route.delivery_locality_id,locality_link_revision:route.locality_link_revision},{action:'order.issue_reviewed_quote',target:ref});
      await orderDone('quoteSent');}),
    withdraw:()=>form('withdraw',`<p>${esc(w('withdrawAsk'))}</p>`,'withdrawNow','withdraw','danger',backToOrder),
    withdrawNow:(_,control)=>run(control,()=>decide('hold','terms_unverified','withdrawn')),
    rejectOrder:()=>form('reject',`<p>${esc(w('rejectAsk'))}</p>${pick('shopRejectReason','rejectReason',[['source_unavailable','notFound'],['unsupported_item','notOurs']],'source_unavailable')}`,'rejectNow','reject','danger',backToOrder),
    rejectNow:(_,control)=>run(control,()=>decide('reject',value('shopRejectReason'),'rejected')),
    startSourcing:(_,control)=>run(control,async()=>{await write(`/queue/custom-requests/${encodeURIComponent(order.order.order_ref)}/prepare`,{});await orderDone('sourcingStarted');}),
    editQuoteDraft:()=>{const d=order.draft,whole=n=>Number.isInteger(n)?String(n/100):'';
      form('editDraft',input('shopDraftShip','shippingEst',whole(d?.shipping_estimate_minor),'inputmode="decimal"')+input('shopDraftFee','serviceFee',whole(d?.service_fee_minor),'inputmode="decimal"')+input('shopDraftTotal','tentativeTotal',whole(d?.tentative_total_minor),'inputmode="decimal"')+input('shopDraftHours','expiryHours',String(d?.expiry_hours??24),'inputmode="numeric"'),'saveQuoteDraft','save','primary',backToOrder);},
    saveQuoteDraft:(_,control)=>run(control,async()=>{const d=order.draft,ship=value('shopDraftShip'),fee=value('shopDraftFee'),tot=value('shopDraftTotal'),hrs=Number(value('shopDraftHours'));
      const s=ship?minor(ship):null,f=fee?minor(fee):null,t=tot?minor(tot):null;
      if((ship&&s===null)||(fee&&f===null)||(tot&&t===null)||!Number.isInteger(hrs)||hrs<1||hrs>720)throw Object.assign(new Error('form'),{shopText:w('badQuoteDraft')});
      await write(`/custom-commerce/quotes/${encodeURIComponent(order.order.order_ref)}/draft`,{expected_order_revision:d?.order_revision??order.issuance?.order_revision??1,expected_draft_revision:d?.draft_revision??0,shipping_estimate_minor:s,service_fee_minor:f,tentative_total_minor:t,expiry_hours:hrs});
      await orderDone('quoteDraftSaved');}),
    prepSource:()=>form('prepareSource',input('shopSrcUrl','sourceUrl','','type="url" placeholder="https://"')+input('shopSrcSpec','exact','','maxlength="240"')+input('shopSrcCost','unitCostSrc','','inputmode="decimal"')+pick('shopSrcCur','currency',[['CNY','CNY'],['USD','USD'],['TJS','TJS']],'CNY')+input('shopSrcQty','availQty',String(order.order.quantity??1),'inputmode="numeric"')+input('shopSrcGrams','parcelGrams','','inputmode="numeric"')+input('shopSrcUntil','sourceValidUntil',dayOf(Date.now()+7*24*HOUR),`type="date" min="${dayOf(Date.now()+24*HOUR)}"`)+file('shopSrcDoc','sourceDoc',DOCS.join(','))+tick('shopSrcNonDisc','confirmSourceNonDisc')+tick('shopSrcTerms','confirmSourceTerms'),'saveQuoteSource','save','primary',backToOrder),
    saveQuoteSource:(_,control)=>run(control,async()=>{const d=order.draft,url=value('shopSrcUrl'),spec=value('shopSrcSpec'),cost=minor(value('shopSrcCost')),cur=value('shopSrcCur'),qty=Number(value('shopSrcQty')),grams=value('shopSrcGrams')?Number(value('shopSrcGrams')):null,until=value('shopSrcUntil'),doc=$('shopSrcDoc')?.files?.[0];
      if(!/^https:\/\/\S{4,}/.test(url)||!spec||!cost||!Number.isInteger(qty)||qty<1||(grams!==null&&(!Number.isInteger(grams)||grams<1))||!until||!isDoc(doc)||!$('shopSrcNonDisc')?.checked||!$('shopSrcTerms')?.checked)throw Object.assign(new Error('form'),{shopText:w('badQuoteSource')});
      const evidence_ref=await upload('supplier_document',doc,fileKey(doc,'qsrc'));
      await write(`/custom-commerce/quotes/${encodeURIComponent(order.order.order_ref)}/issuance/source`,{expected_order_revision:d.order_revision,expected_draft_revision:d.draft_revision,evidence_ref,source_unit_cost_minor:cost,source_currency:cur,available_quantity:qty,...(grams?{parcel_grams:grams}:{}),source_url:url,exact_variant_spec:spec,observed_at:moment(),valid_until:new Date(until+'T23:59:00Z').toISOString(),exact_non_discounted_source_reviewed:true,goods_and_shipment_terms_reviewed:true});
      await orderDone('quoteSourceSaved');}),

    // ---------------------------------------------------------- shipments
    shipments:()=>sheet(w('shipments'),()=>ui.api('/logistics/batches'),data=>list(data.items.map(item=>row(item.code,'shipment',{arg:item.id,glyph:'box',note:[item.carrier_name,item.locality_tj].filter(Boolean).join(' · '),pill:batchStates[item.state]??w('unknown')})),'noShipments')),
    shipment:arg=>sheet(w('shipments'),()=>ui.api('/logistics/batches/'+arg),data=>{shipment=arg;return {title:data.batch.code,body:`<div class="shop-lines">${line('carrier',data.batch.carrier_name||w('unknown'))}${line('trackCode',data.tracking_code||'—')}${line('arrived',data.arrived_at?date(data.arrived_at):'—')}</div>
      ${part('parcels',list(data.parcels.map(item=>row(item.code,'parcel',{arg:item.id,glyph:'box',note:`${item.order_ref} · ${item.quantity} ${w('pieces')}`,pill:custodyStates[item.custody]??w('unknown')})),'noParcels'))}`};},{back:()=>verbs.shipments()}),
    parcel:arg=>sheet(w('parcels'),()=>ui.api(`/logistics/batches/${shipment}/parcels/${arg}`),data=>{parcel={...data,id:arg};
      const ready=!!data.pickup_edits,give=!!data.handover_edits,rd=data.reviewed_delivery;
      const delBtns=!rd?'':[
        rd.phase==='carrier_pending'&&!rd.request_proof?button('deliveryRequestSent','deliveryForm','soft','request_sent'):'',
        rd.phase==='carrier_pending'&&rd.request_proof?button('deliveryQuote','deliveryForm','soft','quote'):'',
        rd.phase==='delivery_consented'?button('deliveryDispatch','deliveryForm','soft','dispatch_confirmed')+button('deliveryUnknown','deliveryForm','soft','dispatch_unknown'):'',
        rd.phase==='dispatch_outcome_unknown'?button('deliveryDispatch','deliveryForm','soft','dispatch_confirmed')+button('deliveryNotSent','deliveryForm','soft','dispatch_not_sent'):'',
      ].filter(Boolean).join('');
      const delPart=rd?part('deliveryTitle',`<div class="shop-lines">${line('deliveryPhase',deliveryPhases[rd.phase]??rd.phase)}${rd.recipient?line('deliveryRecipient',`${rd.recipient.name} · ${rd.recipient.phone} · ${rd.recipient.locality}`):''}${rd.quote?line('deliveryFee',somoni(rd.quote.fee_minor)):''}</div>${delBtns?`<div class="shop-buttons">${delBtns}</div>`:''}`):'';
      const trackBtn=data.tracking_edit_revision?`<div class="shop-buttons">${button('editTrack','editTracking','soft')}</div>`:'';
      return {title:data.parcel.code,body:`<div class="shop-lines">${line('trackCode',data.parcel.tracking_code||'—')}${line('count',String(data.parcel.quantity))}${line('arrived',data.parcel.arrived_at?date(data.parcel.arrived_at):'—')}${data.release?.warehouse_name?line('pickup',data.release.warehouse_name):''}</div>
        ${trackBtn}${delPart}${!rd&&!ready&&!give&&!data.tracking_edit_revision?`<p class="source-note">${esc(w('nothingToDo'))}</p>`:''}`,foot:ready?button('warehouseReady','readyParcel','primary'):give?button('handOver','giveParcel','primary'):''};},{back:()=>verbs.shipment(shipment)}),
    editTracking:()=>form('editTrack',input('shopTrackCode','newTrackCode',parcel.parcel.tracking_code??'','maxlength="80" autocomplete="off"'),'saveTracking','save','primary',()=>verbs.parcel(parcel.id)),
    saveTracking:(_,control)=>run(control,async()=>{const code=value('shopTrackCode');if(!/^[A-Za-z0-9][A-Za-z0-9 ._-]{1,79}$/.test(code))throw Object.assign(new Error('form'),{shopText:w('badTrack')});
      await write(`/logistics/batches/${shipment}/parcels/${parcel.id}/tracking`,{expected_revision:parcel.tracking_edit_revision,tracking_code:code});notice(w('saved'));await verbs.parcel(parcel.id);}),
    deliveryForm:arg=>{const rd=parcel.reviewed_delivery;if(!rd)return;parcel.delAction=arg;
      const fields=arg==='request_sent'?file('shopDelDoc1','deliveryRequestProof',DOCS.join(','))+tick('shopSure','confirmSameCarrier')
        :arg==='quote'?input('shopDelFee','deliveryFee','','inputmode="decimal"')+area('shopDelTj','deliveryTermsTj','',1000)+area('shopDelRu','deliveryTermsRu','',1000)+input('shopDelExp','validTill',dayOf(Date.now()+2*24*HOUR),`type="date" min="${dayOf(Date.now()+24*HOUR)}"`)+file('shopDelDoc2','deliveryQuoteProof',DOCS.join(','))+tick('shopSure','confirmSameCarrier')
        :arg==='dispatch_confirmed'?file('shopDelDoc1','deliveryDispatchProof',DOCS.join(','))+tick('shopSure','confirmSameDispatched')
        :arg==='dispatch_unknown'?file('shopDelDoc1','deliveryAttemptProof',DOCS.join(','))
        :file('shopDelDoc1','deliveryCancelProof',DOCS.join(','))+tick('shopSure','confirmNoCompeting');
      form('deliveryTitle',fields,'saveDelivery','save','primary',()=>verbs.parcel(parcel.id));},
    saveDelivery:(_,control)=>run(control,async()=>{const rd=parcel.reviewed_delivery,act=parcel.delAction,d1=$('shopDelDoc1')?.files?.[0],d2=$('shopDelDoc2')?.files?.[0];
      let body=null;
      if(act==='request_sent'){if(!isDoc(d1)||!$('shopSure')?.checked)throw Object.assign(new Error('form'),{shopText:w('badDelivery')});
        body={action:'request_sent',intent_revision:rd.intent_revision,request_proof:await upload('delivery_proof',d1,fileKey(d1,'dreq')),confirmed_same_carrier_parcel_and_destination:true};}
      else if(act==='quote'){const fee=minor(value('shopDelFee')),tj=value('shopDelTj'),ru=value('shopDelRu'),exp=value('shopDelExp');
        if(fee===null||!tj||!ru||!exp||!rd.request_proof||!isDoc(d2)||!$('shopSure')?.checked)throw Object.assign(new Error('form'),{shopText:w('badDelivery')});
        const qP=await upload('delivery_proof',d2,fileKey(d2,'dq'));
        body={action:'quote',intent_revision:rd.intent_revision,fee_minor:fee,terms_tj:tj,terms_ru:ru,expires_at:new Date(exp+'T23:59:00Z').toISOString(),request_proof:rd.request_proof,quote_proof:qP,confirmed_same_carrier_parcel_and_destination:true};}
      else if(act==='dispatch_confirmed'){if(!isDoc(d1)||!$('shopSure')?.checked)throw Object.assign(new Error('form'),{shopText:w('badDelivery')});
        body={action:'dispatch_confirmed',intent_revision:rd.intent_revision,dispatch_proof:await upload('delivery_proof',d1,fileKey(d1,'ddisp')),...(rd.attempt_proof?{expected_attempt_proof:rd.attempt_proof}:{}),confirmed_same_carrier_dispatched:true};}
      else if(act==='dispatch_unknown'){if(!isDoc(d1))throw Object.assign(new Error('form'),{shopText:w('badDelivery')});
        body={action:'dispatch_unknown',intent_revision:rd.intent_revision,attempt_proof:await upload('delivery_proof',d1,fileKey(d1,'datt'))};}
      else{if(!isDoc(d1)||!rd.attempt_proof||!$('shopSure')?.checked)throw Object.assign(new Error('form'),{shopText:w('badDelivery')});
        body={action:'dispatch_not_sent',intent_revision:rd.intent_revision,expected_attempt_proof:rd.attempt_proof,cancellation_proof:await upload('delivery_proof',d1,fileKey(d1,'dcanc')),confirmed_no_competing_delivery:true};}
      await write(`/logistics/batches/${shipment}/parcels/${parcel.id}/delivery`,body);notice(w('saved'));await verbs.parcel(parcel.id);}),
    readyParcel:()=>form('warehouseReady',file('shopParcelDoc','warehouseProof',[...PHOTO_TYPES,'application/pdf'].join(','))+pick('shopIdMode','giveBy',[['phone_only','byPhone'],['name_and_phone','byNamePhone']],'phone_only')+sure('confirmReady'),'readyNow','warehouseReady','primary',()=>verbs.parcel(parcel.id)),
    readyNow:(_,control)=>run(control,async()=>{const evidence_ref=await parcelProof();
      await write(`/logistics/batches/${shipment}/parcels/${parcel.id}/pickup-ready`,{expected_parcel_revision:parcel.pickup_edits.parcel_revision,expected_order_revision:parcel.pickup_edits.order_revision,evidence_ref,id_mode:value('shopIdMode'),confirmed_carrier_warehouse_ready_and_identification_reviewed:true});
      notice(w('saved'));await verbs.parcel(parcel.id);}),
    giveParcel:()=>form('handOver',file('shopParcelDoc','handoverProof',[...PHOTO_TYPES,'application/pdf'].join(','))+sure('confirmHandover'),'giveNow','handOver','primary',()=>verbs.parcel(parcel.id)),
    giveNow:(_,control)=>run(control,async()=>{const evidence_ref=await parcelProof();
      await write(`/logistics/batches/${shipment}/parcels/${parcel.id}/handover`,{expected_release_revision:parcel.handover_edits.release_revision,expected_parcel_revision:parcel.handover_edits.parcel_revision,evidence_ref,occurred_at:moment(),confirmed_physical_handover_to_authorized_recipient:true});
      notice(w('saved'));await verbs.parcel(parcel.id);}),

    // ---------------------------------------------------------- returns
    returns:(arg='active')=>sheet(w('returnsTitle'),()=>ui.api('/return-cases?view='+arg),data=>{returned=data.items;returnView=arg;
      return `${viewChips('returns',[['active','going'],['history','done']],arg)}${list(returned.map(item=>{const [label,tone]=returnStates[item.status]??[w('unknown'),'gray'];return row(item.title_tj||item.title_ru||item.order_ref,'returnCase',{arg:item.case_ref,glyph:'shield',note:returnReasons[item.reason_code]??item.reason_code,pill:label,tone});}),'noReturns')}`;}),
    returnCase:(arg,control)=>{const ref=arg.replace('money:','');
      if(control)returnsBack=arg===ref?()=>verbs.returns(returnView):()=>verbs.moneyBack();
      return sheet(w('returnsTitle'),async()=>{
        const pick=view=>ui.api('/return-cases?view='+view).then(({items})=>items.find(one=>one.case_ref===ref));
        const [data,back,item]=await Promise.all([ui.api(`/return-cases/${ref}/review`),readMoneyBack(),returned.find(one=>one.case_ref===ref)??pick('active').then(found=>found??pick('history'))]);
        if(!item)throw new Error('missing');
        return {...item,...data,review:data.case_review,ready:back.accounts_ready,owed:back.cancelled.find(one=>one.case_ref===ref)??null};
      },data=>{returnCase=data;const {review,refund,destination,eligible,owed}=data,open=review.status==='active',sum=refund?.amount_minor??eligible?.amount_minor??owed?.amount_minor,suffix=(refund??destination??eligible)?.account_suffix;
        const facts=`<div class="shop-lines">${line('rejectReason',returnReasons[data.reason_code]??data.reason_code)}${line('count',String(data.quantity))}`;
        // A buyer who cancelled before the purchase is only paid back.
        if(data.route==='pre_purchase_cancellation'){
          const paid=refund?.status==='verified_refund',step=paid||!owed?null:owed.step;
          const hint=paid?'':!owed?'noMoneyCame':step==='account'?data.ready?'waitsAccount':'noAccountKey':{check:'checkHint',approve:'approveHint',transfer:'transferHint'}[step];
          return {title:data.order_ref,body:`${facts}${suffix?line('account',at(suffix)):''}${sum?line(paid?'refunded':'toReturn',somoni(sum),true):''}</div>${hint?`<p class="source-note">${esc(w(hint))}</p>`:''}${problem}`,
            foot:!open||paid?'':step==='check'&&destination?button('checkAccount','checkAccount','primary'):step==='approve'&&eligible?button('approveRefund','approveRefund','primary'):step==='transfer'&&refund?.can_record_transfer?button('recordTransfer','recordTransfer','primary'):''};
        }
        return {title:data.order_ref,body:`${facts}${line('where',returnPlaces[data.custody_state]??w('unknown'))}${line('proof',w(data.evidence_status==='provided'?'proofGiven':'proofNone'))}${data.verified_refunded_minor?line('refunded',somoni(data.verified_refunded_minor)):''}</div>
          ${review.decision?`<p class="source-note">${esc(w(review.decision==='needs_evidence'?'asked':'reviewed'))}</p>`:''}${open?`<p class="source-note">${esc(w('afterPurchase'))}</p>`:''}
          ${open&&review.decision!=='needs_evidence'?button('askProof','askProof'):''}${problem}`,foot:open?button('reviewed','reviewCase','primary'):''};},{back:returnsBack});},
    askProof:(_,control)=>run(control,async()=>{await write(`/return-cases/${returnCase.case_ref}/review`,{expected_revision:returnCase.review.revision,decision:'needs_evidence'});notice(w('asked'));await verbs.returnCase(returnCase.case_ref);}),
    reviewCase:()=>form('reviewed',file('shopParcelDoc','reviewProof',[...PHOTO_TYPES,'application/pdf'].join(','))+sure('confirmReview'),'reviewNow','reviewed','primary',()=>verbs.returnCase(returnCase.case_ref)),
    reviewNow:(_,control)=>run(control,async()=>{const evidence_ref=await parcelProof('supplier_document');await write(`/return-cases/${returnCase.case_ref}/review`,{expected_revision:returnCase.review.revision,decision:'remedy_reviewed',evidence_ref,confirmed_case_evidence:true});notice(w('saved'));await verbs.returnCase(returnCase.case_ref);}),

    // ---------------------------------------------------------- payments
    payments:()=>sheet(w('payments'),()=>ui.api('/custom-commerce/payments'),({items})=>list(items.map(item=>{
      const part=item.verified_minor&&item.payment_state!=='verified_paid',[label,tone]=part?[w('short'),'amber']:payStates[item.payment_state]??[w('unknown'),'gray'];
      return row(item.order_ref,'payment',{arg:'list:'+item.order_ref,glyph:'wallet',note:somoni(item.due_minor),pill:label,tone});}),'noPayments')),
    payment:(arg,control)=>{const cut=arg.indexOf(':'),from=arg.slice(0,cut),ref=arg.slice(cut+1);
      if(control)payBack=from==='order'?backToOrder:from==='list'?()=>verbs.payments():null;
      return sheet(w('payment'),()=>ui.api('/custom-commerce/payments/'+encodeURIComponent(ref)).catch(error=>{if(error.status===404)return null;throw error;}),data=>{
        if(!data){paying=null;return `<p class="source-note">${esc(w('noPayment'))}</p>`;}
        paying={...data.payment,receipts:data.receipts};const {payment}=data;
        const receipts=data.receipts.map(item=>{const waits=item.status==='pending_owner_verification',refused=refusals[item.reason_code];
          const [label,tone]=waits?['receiptNew','amber']:item.status==='verified_credited'?['receiptCounted','green']:['receiptRefused','gray'];
          return `<div class="shop-receipt">${item.evidence_id?item.content_type?.startsWith('image/')?img(item.evidence_id,'is-full'):button('openFile','openFile','soft',item.evidence_id):`<p class="source-note">${esc(w('noFile'))}</p>`}
            <div class="shop-head"><span class="pill ${tone}">${esc(w(label))}</span><small>${esc([refused,date(item.submitted_at)].filter(Boolean).join(' · '))}</small></div>${waits?button('refuseReceipt','refuseReceipt','danger',item.id):''}</div>`;}).join('');
        return {title:payment.order_ref,body:`${payment.title?`<p class="shop-request">${esc(payment.title)}</p>`:''}<div class="shop-lines">${line('due',somoni(payment.due_minor),true)}${payment.received_minor?line('came',somoni(payment.received_minor)):''}${payment.received_minor&&payment.remaining_minor?line('short',somoni(payment.remaining_minor)):''}${payment.extra_minor?line('extra',somoni(payment.extra_minor)):''}${line('account',`${payment.bank_name} ${at(payment.account_suffix)}`)}${payment.payment_state==='verified_paid'?'':line('validTill',date(payment.expires_at))}</div>
          ${part('receipts',receipts||`<p class="source-note">${esc(w('noReceipts'))}</p>`)}${problem}`,foot:button('bankSaw','bankSaw',payment.remaining_minor&&!payment.refund_approved?'primary':'')};
      },{back:payBack});},
    openFile:(arg,control)=>run(control,async()=>{const {blob,url}=await picture(arg),link=document.createElement('a');link.href=url;link.download=`${arg}.${blob.type.split('/')[1]||'pdf'}`;link.click();}),
    refuseReceipt:arg=>{paying.refusing=arg;form('refuseReceipt',`${choose('shopRefusal','rejectReason',Object.entries(refusals),'unreadable_image')}<p class="source-note">${esc(w('refuseReceiptAsk'))}</p>`,'refuseReceiptNow','refuseReceipt','danger',()=>verbs.payment('same:'+paying.order_ref));},
    refuseReceiptNow:(_,control)=>run(control,async()=>{const item=paying.receipts.find(one=>one.id===paying.refusing);
      await write(`/custom-commerce/payments/${encodeURIComponent(paying.order_ref)}/receipts/${item.id}/reject`,{expected_revision:item.revision,reason_code:value('shopRefusal')},{action:'payment.reject_receipt',target:item.id});
      notice(w('receiptGone'));await verbs.payment('same:'+paying.order_ref);void ui.refresh();}),
    bankSaw:()=>{const rest=paying.refund_approved?0:paying.remaining_minor;
      form('bankSaw',`<div class="shop-lines">${line('account',`${paying.bank_name} ${at(paying.account_suffix)}`)}${line('due',somoni(paying.due_minor))}</div>
        ${input('shopBankSum','bankSum',rest?String(rest/100):'','inputmode="decimal" autocomplete="off"')}${bankFields('bankProof','cameAt')}<p class="source-note" id="shopForecast" role="status"></p>${tick('shopSure','sawInBank')}`,'saveBank','approve','primary',()=>verbs.payment('same:'+paying.order_ref));forecast();},
    saveBank:(_,control)=>run(control,async()=>{const amount_minor=minor(value('shopBankSum')),chosen=$('shopBankDoc')?.files?.[0],bank_reference=bankRef(),received_at=fromBank(value('shopBankTime'));
      if(!amount_minor||!isDoc(chosen)||!bank_reference||!received_at||!$('shopSure').checked)throw Object.assign(new Error('form'),{shopText:w('badBank')});
      if(Date.parse(received_at)>Date.now()||Date.parse(received_at)+60000<=Date.parse(paying.issued_at))throw Object.assign(new Error('form'),{shopText:w('bankDiffers')});
      const statement_evidence=await upload('payment_receipt',chosen,fileKey(chosen,'bank')),waiting=paying.receipts.filter(item=>item.status==='pending_owner_verification');
      // The oldest picture that waits is the one this money answers.
      const body={expected_revision:paying.revision,statement_evidence,bank_reference,amount_minor,received_at:received_at<paying.issued_at?paying.issued_at:received_at,receiving_version:paying.receiving_version,account_suffix:paying.account_suffix,
        actual_bank_entry_verified:true,...(waiting.length?{receipt_id:waiting.at(-1).id}:{})};
      await unless('bankDiffers',write(`/custom-commerce/payments/${encodeURIComponent(paying.order_ref)}/bank-review`,body,{action:'payment.reconcile_bank',target:paying.instruction_id,exact:true}));
      notice(w('paySaved'));await verbs.payment('same:'+paying.order_ref);void ui.refresh();}),

    // ---------------------------------------------------------- money that goes back
    moneyBack:()=>sheet(w('moneyBack'),readMoneyBack,data=>`${data.accounts_ready?'':`<p class="alert" role="alert">${esc(w('noAccountKey'))}</p>`}${list([...data.owed.map(debtRow),
      ...data.cancelled.map(item=>row(somoni(item.amount_minor),'returnCase',{arg:'money:'+item.case_ref,glyph:'shield',note:`${w('cancelledOrder')} · ${item.order_ref}`,pill:w(refundSteps[item.step]??'unknown'),tone:item.step==='account'?'gray':'amber'}))],'nothingOwed')}`),
    payback:arg=>sheet(w('moneyBack'),()=>readMoneyBack().then(({owed})=>owed.find(item=>item.id===arg)??null),item=>{paying={debt:item};
      if(!item)return `<p class="source-note">${esc(w('nothingOwed'))}</p>`;
      return {title:item.order_ref,body:`<div class="shop-lines">${line('rejectReason',w(item.kind==='extra_payment'?'extraPayment':'unusedLeft'))}${line('toReturn',somoni(item.amount_minor),true)}</div>
        <form class="shop-form"><p class="source-note">${esc(w('transferHint'))}</p>${input('shopSuffix','lastFour','','maxlength="4" autocomplete="off"')}${bankFields('transferProof','sentAt')}${tick('shopSure','iSent')}${problem}</form>`,foot:button('recordTransfer','savePayback','primary')};},{back:()=>verbs.moneyBack()}),
    savePayback:(_,control)=>run(control,async()=>{const {debt}=paying,chosen=$('shopBankDoc')?.files?.[0],bank_reference=bankRef(),paid_at=fromBank(value('shopBankTime')),account_suffix=value('shopSuffix');
      if(!isDoc(chosen)||!bank_reference||!paid_at||!/^[A-Za-z0-9]{4}$/.test(account_suffix)||!$('shopSure').checked)throw Object.assign(new Error('form'),{shopText:w('badTransfer')});
      const evidence_ref=await upload('payment_receipt',chosen,fileKey(chosen,'payback'));
      await unless('transferDiffers',write('/custom-commerce/money-back/'+debt.id,{amount_minor:debt.amount_minor,account_suffix,bank_reference,paid_at,evidence_ref,confirmed_actual_outgoing_bank_transfer:true},{action:'refund.record_payback',target:debt.id,create:true}));
      notice(w('refundSaved'));await verbs.moneyBack();void ui.refresh();}),
    checkAccount:()=>form('checkAccount',`<div class="shop-lines">${line('account',at(returnCase.destination.account_suffix))}</div>${input('shopBank','bankName','','maxlength="80" autocomplete="off"')}${input('shopAccount','fullAccount','','maxlength="48" autocomplete="off"')}
      ${file('shopBankDoc','accountProof',DOCS.join(','))}${tick('shopSure','buyerAsked')}`,'saveAccountCheck','checkAccount','primary',()=>verbs.returnCase(returnCase.case_ref)),
    saveAccountCheck:(_,control)=>run(control,async()=>{const chosen=$('shopBankDoc')?.files?.[0],bank_name=value('shopBank'),bank_account=value('shopAccount'),{destination,case_ref}=returnCase;
      if(!isDoc(chosen)||bank_name.length<2||!/^[A-Za-z0-9]{8,34}$/.test(bank_account.replace(/[ -]/g,''))||!$('shopSure').checked)throw Object.assign(new Error('form'),{shopText:w('badAccount')});
      const bank_statement_proof=await upload('payment_receipt',chosen,fileKey(chosen,'account'));
      await unless('accountDiffers',write(`/return-cases/${case_ref}/refund-destination-review`,{destination_version:destination.version,expected_revision:destination.revision,bank_statement_proof,confirmed_customer_requested_destination:true,bank_account,bank_name},{action:'refunds.destination_review',target:case_ref}));
      // Typed once: the same account is needed again when the transfer is written down.
      refundTo={case_ref,bank_name,bank_account};notice(w('accountChecked'));await verbs.returnCase(case_ref);}),
    approveRefund:(_,control)=>run(control,async()=>{const {eligible,case_ref}=returnCase;
      await write(`/return-cases/${case_ref}/refund-approval`,{expected_revision:eligible.case_revision,destination_version:eligible.destination_version,destination_revision:eligible.destination_revision,confirmed_customer_destination_and_whole_unused_deposit:true},{action:'refund.approve_reviewed_return',target:case_ref,exact:true});
      notice(w('refundApproved'));await verbs.returnCase(case_ref);void ui.refresh();}),
    recordTransfer:()=>{const {refund,case_ref}=returnCase,known=refundTo?.case_ref===case_ref?refundTo:null;
      form('recordTransfer',`<div class="shop-lines">${line('account',at(refund.account_suffix))}${line('toReturn',somoni(refund.amount_minor),true)}</div>${input('shopBank','bankName',known?.bank_name,'maxlength="80" autocomplete="off"')}${input('shopAccount','fullAccount',known?.bank_account,'maxlength="48" autocomplete="off"')}
        ${bankFields('transferProof','sentAt')}${tick('shopSure','iSent')}`,'saveTransfer','recordTransfer','primary',()=>verbs.returnCase(case_ref));},
    saveTransfer:(_,control)=>run(control,async()=>{const {refund,case_ref}=returnCase,chosen=$('shopBankDoc')?.files?.[0],bank_reference=bankRef(),occurred_at=fromBank(value('shopBankTime')),bank_name=value('shopBank'),bank_account=value('shopAccount');
      if(!isDoc(chosen)||!bank_reference||!occurred_at||bank_name.length<2||!/^[A-Za-z0-9]{8,34}$/.test(bank_account.replace(/[ -]/g,''))||!$('shopSure').checked)throw Object.assign(new Error('form'),{shopText:w('badTransfer')});
      const statement_evidence=await upload('payment_receipt',chosen,fileKey(chosen,'refund'));
      const covers={expected_revision:refund.revision,receiving_destination_version:refund.destination_version,statement_evidence,bank_reference,bank_amount_minor:refund.amount_minor,account_suffix:refund.account_suffix,occurred_at,confirmed_actual_outgoing_bank_transfer:true};
      await unless('transferDiffers',write(`/return-cases/${case_ref}/refunds/${refund.id}/transfer`,{...covers,bank_account,bank_name},{action:'refund.record_reviewed_transfer',target:refund.id,exact:true,covers}));
      refundTo=null;notice(w('refundSaved'));await verbs.returnCase(case_ref);void ui.refresh();}),

    // ---------------------------------------------------------- receiving accounts
    accounts:()=>sheet(w('accounts'),()=>Promise.all([ui.api('/receiving-methods?include=permit'),ui.api('/receiving-methods/activation-policy'),ui.api('/checkout-terms')]),([found,{policy},{terms}])=>{methods=found.methods;sellerTerms=policy;
      
      // A payment opens only while this day is later than the price's own.
      return list(methods.map(item=>{const over=item.active&&Date.parse(item.permit_until)<=Date.now();
        return row(item.bank_name,'accountState',{arg:item.id,glyph:'wallet',note:[item.account_or_card,item.active&&item.permit_until?`${w('until')}: ${date(item.permit_until)}`:'',item.active&&item.permit_document===false?w('noPermit'):''].filter(Boolean).join(' · '),pill:w(over?'expired':item.active?'works':'shut'),tone:over?'amber':item.active?'green':'gray'});}),'noAccounts')+(policy&&!terms?.payment_collection_approved?`<p class="alert" role="alert">${esc(w('collectingOff'))}</p>`:'');},{foot:button('addAccount','addAccount','primary')}),
    addAccount:()=>form('addAccount',`${input('shopBank','bankName','','maxlength="120" autocomplete="off"')}${input('shopHolder','owner',sellerTerms?.seller_legal_name,'maxlength="160" autocomplete="off"')}${input('shopAccount','accountNumber','','maxlength="80" autocomplete="off"')}<p class="source-note">${esc(w('accountHint'))}</p>`,'saveAccount','save','primary',()=>verbs.accounts()),
    saveAccount:(_,control)=>run(control,async()=>{const body={bank_name:value('shopBank'),recipient_name:value('shopHolder'),account_or_card:value('shopAccount')};
      if(body.bank_name.length<2||body.recipient_name.length<2||!/^[A-Za-z0-9 .-]{8,80}$/.test(body.account_or_card))throw Object.assign(new Error('form'),{shopText:w('badMethod')});
      await write('/receiving-methods/drafts',body,{action:'receiving.prepare_draft',target:'shop-receiving-draft',create:true});notice(w('accountAdded'));await verbs.accounts();}),
    accountState:arg=>{const item=methods.find(one=>one.id===arg);if(!item)return;paying={method:item};
      const back=()=>verbs.accounts(),head=`<div class="shop-lines">${line('account',`${item.bank_name} ${item.account_or_card}`)}</div>`;
      if(item.active)return form('closeAccount',`${head}<p>${esc(w('closeAccountAsk'))}</p>`,'closeAccount','closeAccount','danger',back);
      if(!sellerTerms)return place(w('openAccount'),`<div class="shop-page">${head}<p class="source-note">${esc(w('termsMissing'))}</p>${button('addTerms','terms','soft','settings')}</div>`,'',back);
      form('openAccount',`${head}${file('shopPermit','bankPermit',DOCS.join(','))}${input('shopPermitUntil','permitUntil','',`type="date" min="${dayOf(Date.now()+24*HOUR)}" max="${dayOf(sellerTerms.valid_until)}"`)}<p class="source-note">${esc(w('permitHint'))}</p>${tick('shopSure','checkedNumber')}${tick('shopForShop','forShop')}`,'openAccount','openAccount','primary',back);},
    openAccount:(_,control)=>run(control,async()=>{const {method}=paying,chosen=$('shopPermit')?.files?.[0],day=value('shopPermitUntil');
      // Without a paper there is no day and no word of the bank either; the account then lives as long as the terms.
      if(!$('shopSure').checked||(chosen?!isDoc(chosen)||!day||!$('shopForShop').checked:day||$('shopForShop').checked))throw Object.assign(new Error('form'),{shopText:w('badPermit')});
      const bank_authorization_ref=chosen?await upload('supplier_document',chosen,fileKey(chosen,'permit')):null,end=chosen?Date.parse(day+'T23:59:00'):Infinity,last=Date.parse(sellerTerms.valid_until);
      await unless('nameDiffers',write(`/receiving-methods/${method.id}/state`,{state:'active',expected_revision:method.revision,policy_version:sellerTerms.version,bank_authorization_ref,authorization_valid_until:new Date(Math.min(end,last)).toISOString(),checked_exact_bank_and_account:true,approved_for_commercial_receipts:!!chosen},{action:'receiving.activate_method',target:method.id,exact:true}));
      notice(w('accountOpened'));await verbs.accounts();}),
    closeAccount:(_,control)=>run(control,async()=>{const {method}=paying;await write(`/receiving-methods/${method.id}/state`,{state:'inactive',expected_revision:method.revision},{action:'receiving.deactivate_method',target:method.id});notice(w('accountClosed'));await verbs.accounts();}),

    // ---------------------------------------------------------- limits
    limits:()=>sheet(w('limits'),()=>ui.api('/finance/settings?include=capacity'),data=>{limit=data.settings;const whole=amount=>Number.isInteger(amount)?String(amount/100):'';
      return `${data.liquidity_shortage?`<p class="alert" role="alert">${esc(w('shortage'))}</p>`:''}<form class="shop-form">${input('shopBudget','budget',whole(limit?.budget_tjs_minor),'inputmode="decimal" autocomplete="off"')}${input('shopReserve','reserve',whole(limit?.protected_reserve_tjs_minor),'inputmode="decimal" autocomplete="off"')}
        ${input('shopMinMargin','minMargin',whole(limit?.min_margin_bps),'inputmode="decimal" autocomplete="off"')}${input('shopTargetMargin','targetMargin',whole(limit?.target_margin_bps),'inputmode="decimal" autocomplete="off"')}<p class="source-note">${esc(w('limitsHint'))}</p>${problem}</form>`;},{foot:button('save','saveLimits','primary')}),
    saveLimits:(_,control)=>run(control,async()=>{const budget=value('shopBudget'),reserve=value('shopReserve'),body={expected_version:limit?.version??0,budget_tjs_minor:budget?minor(budget):null,protected_reserve_tjs_minor:reserve?minor(reserve):null,min_margin_bps:percent(value('shopMinMargin')),target_margin_bps:percent(value('shopTargetMargin'))};
      if(budget&&body.budget_tjs_minor===null||reserve&&body.protected_reserve_tjs_minor===null||body.min_margin_bps===null||body.target_margin_bps===null||body.min_margin_bps>body.target_margin_bps)throw Object.assign(new Error('form'),{shopText:w('badLimits')});
      await write('/finance/settings',body,{action:'finance.settings_update',target:'shop-finance-settings',create:true});notice(w('limitsSaved'));await verbs.limits();}),

    // ---------------------------------------------------------- ledger and the owner's own time
    ledger:(arg='30:cash')=>sheet(w('ledger'),()=>readLedger(arg),data=>{book={arg,next:data.next_offset};const [days,filter]=arg.split(':');
      return `${viewChips('ledger',['7','30','90'].map(key=>[`${key}:${filter}`,'days'+key]),arg)}${viewChips('ledger',[['cash','cashOnly'],['liability','debts'],['expense','costs'],['all','all']].map(([key,label])=>[`${days}:${key}`,label]),arg)}
        <div id="shopEntries">${list(data.items.map(entryRow),'noEntries')}</div>${book.next===null?'':button('more','ledgerMore')}${problem}`;}),
    ledgerMore:(_,control)=>run(control,async()=>{const data=await readLedger(book.arg,book.next);$('shopEntries')?.querySelector('.management-list')?.insertAdjacentHTML('beforeend',data.items.map(entryRow).join(''));book.next=data.next_offset;if(book.next===null)control.remove();}),
    workTime:(arg='')=>sheet(w('workTime'),()=>ui.api('/finance/owner-work-time'+(arg?'?week='+arg:'')),data=>{worked=data;const move=days=>new Date(Date.parse(data.week_monday+'T00:00:00Z')+days*24*HOUR).toISOString().slice(0,10);
      return `<div class="shop-lines">${line('weekOf',`${data.week_monday.split('-').reverse().slice(0,2).join('.')} – ${move(6).split('-').reverse().slice(0,2).join('.')}`)}${data.time_cost_tjs_minor===null?'':line('weekCost',somoni(data.time_cost_tjs_minor))}</div>
        <form class="shop-form">${input('shopHours','workHours',data.worked_minutes===null?'':String(Math.round(data.worked_minutes/60*100)/100),'inputmode="decimal" autocomplete="off"')}${input('shopHourValue','hourValue',data.hourly_value_tjs_minor===null?'':String(data.hourly_value_tjs_minor/100),'inputmode="decimal" autocomplete="off"')}<p class="source-note">${esc(w('workHint'))}</p>${problem}</form>
        <div class="shop-buttons">${button('earlier','workTime','soft',move(-7))}${data.week_monday<data.current_week?button('later','workTime','soft',move(7)):''}</div>`;},{foot:button('save','saveWork','primary')}),
    saveWork:(_,control)=>run(control,async()=>{const text=value('shopHours').replace(',','.'),worth=value('shopHourValue'),worked_minutes=/^\d{1,3}(\.\d{1,2})?$/.test(text)?Math.round(Number(text)*60):-1,hourly_value_tjs_minor=worth?minor(worth):null;
      if(worked_minutes<0||worked_minutes>10080||worth&&hourly_value_tjs_minor===null)throw Object.assign(new Error('form'),{shopText:w('badHours')});
      await write('/finance/owner-work-time',{week_monday:worked.week_monday,expected_version:worked.version,worked_minutes,hourly_value_tjs_minor});notice(w('saved'));await verbs.workTime(worked.week_monday);}),

    // ---------------------------------------------------------- customers' letters
    letters:(arg='open')=>sheet(w('letters'),()=>ui.api('/support?view='+arg),data=>{letters=data.cases;lettersView=arg;
      return `${viewChips('letters',[['open','openLetters'],['resolved','closedLetters']],arg)}${list(letters.map(item=>row(short(item.message),'letter',{arg:item.id,glyph:'mega',note:[item.order_ref,date(item.created_at)].filter(Boolean).join(' · ')})),'noLetters')}`;}),
    letter:arg=>sheet(w('letters'),async()=>letters.find(item=>item.id===arg)??(await ui.api('/support?view=open')).cases.find(item=>item.id===arg)??null,item=>{letter=item;if(!item)return `<p class="source-note">${esc(w('letterGone'))}</p>`;
      return {body:`<p class="shop-request">${esc(item.message)}</p><p class="source-note">${esc([item.order_ref,date(item.created_at)].filter(Boolean).join(' · '))}</p>${item.reply?part('answer',`<p class="shop-request">${esc(item.reply)}</p>`):''}
        ${item.status==='resolved'||item.customer_status==='deleted'?'':`<form class="shop-form">${field('shopAnswer','answer','<textarea id="shopAnswer" class="input" rows="5" maxlength="2000"></textarea>')}${problem}</form>`}`,foot:item.status==='resolved'||item.customer_status==='deleted'?'':button('sendAnswer','sendAnswer','primary')};},{back:()=>verbs.letters(lettersView)}),
    sendAnswer:(_,control)=>run(control,async()=>{const reply=value('shopAnswer');if(reply.length<2)throw Object.assign(new Error('form'),{shopText:w('shortAnswer')});
      await write('/support/'+letter.id,{expected_revision:letter.revision,status:'resolved',reply});letters=letters.filter(item=>item.id!==letter.id);notice(w('answered'));await verbs.letters('open');void ui.refresh();}),

    alert:arg=>sheet(w('alertTitle'),async()=>(await ui.api('/reports/alerts?state=OPEN')).alerts.find(item=>item.id===arg)??null,item=>{warning=item;if(!item)return `<p class="source-note">${esc(w('alertGone'))}</p>`;
      const product=/[?&]record=(prd_[A-Za-z0-9_-]+)$/.exec(item.canonicalActionPath??'')?.[1];
      return {body:`<h3>${esc(item.title)}</h3><p class="shop-request">${esc(item.summary)}</p><p class="source-note">${esc(date(item.createdAt))}</p>${problem}`,
        foot:(product?button('toProduct','product','primary',product):'')+button('settle','settleAlert',product?'soft':'primary')};}),
    settleAlert:(_,control)=>run(control,async()=>{await write(`/reports/alerts/${warning.id}/resolve`,{expected_revision:warning.revision});ui.close();notice(w('settled'));void ui.refresh();}),

    // ---------------------------------------------------------- agent tasks and intake
    tasks:(arg='attention')=>sheet(w('tasks'),()=>ui.api('/catalog/jobs?view='+arg),data=>{jobs=data.items;jobsView=arg;
      const steps=item=>{const settled=['NONE','DONE'].includes(item.external_effect_state);if(['SUCCEEDED','CANCELLED'].includes(item.state))return [];
        if(item.owner_holding)return settled?[...(item.kind==='catalog.intake'?[]:['complete']),'hand_back','cancel']:['done','not_done','hand_back'];
        return ['take_over',...(settled&&item.state==='BLOCKED'?['unblock']:[]),...(settled&&item.state!=='FAILED'?['cancel']:[])];};
      const tone={BLOCKED:'amber',FAILED:'red',SUCCEEDED:'green'};
      return `<div class="segmented is-chips" role="group">${['attention','waiting','finished'].map(key=>`<button type="button" data-shop="tasks" data-arg="${key}" class="${key===arg?'active':''}" aria-pressed="${key===arg}">${esc(w(key))}</button>`).join('')}</div>
        ${list(jobs.map(item=>`<div class="management-row shop-code"><strong>${esc(item.title_tj||item.title_ru||w('untitled'))}<small>${esc(jobKinds[item.kind]??item.kind)} · ${esc(date(item.updated_at))}</small></strong><span class="pill ${tone[item.state]??'gray'}">${esc(jobStates[item.state]??item.state)}</span>${steps(item).length?`<div class="shop-buttons">${steps(item).map(step=>`<button type="button" class="btn ${step==='cancel'?'danger':'soft'}" data-shop="taskStep" data-arg="${esc(item.id)}:${step}">${esc(jobSteps[step])}</button>`).join('')}</div>`:''}</div>`),'noTasks')}${problem}`;}),
    taskStep:(arg,control)=>run(control,async()=>{const cut=arg.lastIndexOf(':'),item=jobs.find(one=>one.id===arg.slice(0,cut)),step=arg.slice(cut+1);
      await write('/catalog/jobs/'+item.id,step==='done'||step==='not_done'?{action:'settle',effect:step==='done'?'DONE':'NONE',expected_revision:item.revision}:{action:step,expected_revision:item.revision});await verbs.tasks(jobsView);}),
    intake:()=>sheet(w('intake'),()=>ui.api('/intake'),data=>{drafts=data.drafts;
      const rows=data.drafts.filter(item=>!['SUCCEEDED','CANCELLED'].includes(item.state)).map(item=>row(item.source_url||w('untitled'),'fillIntake',{arg:item.job_id,glyph:'link',note:item.missing_fields.length?`${w('missing')}: ${item.missing_fields.map(key=>missingFields[key]??key).join(', ')}`:jobStates[item.state]??item.state}));
      return `<form class="shop-form"><p class="source-note">${esc(w('intakeHint'))}</p>${input('shopIntakeLink','intakeLink','','type="url" inputmode="url" placeholder="https://"')}${pick('shopIntakeChannel','from',[['laklak','laklak'],['china','china']],'laklak')}${file('shopIntakePhoto','photo',PHOTO_TYPES.join(','))}${problem}</form>${part('intakeOpen',list(rows,'noIntake'))}`;
    },{foot:button('save','sendIntake','primary')}),
    sendIntake:(_,control)=>run(control,async()=>{const link=value('shopIntakeLink'),photo=photoFile('shopIntakePhoto');if(!/^https:\/\/\S+$/.test(link))throw Object.assign(new Error('form'),{shopText:w('intakeLink')});
      const evidence_ids=photo?[await upload('listing_capture',photo,crypto.randomUUID().replaceAll('-',''))]:[];
      await write('/intake',{source_url:link,channel:value('shopIntakeChannel'),...(evidence_ids.length?{evidence_ids}:{})});notice(w('intakeSent'));await verbs.intake();}),
    fillIntake:arg=>{const item=drafts.find(one=>one.job_id===arg);if(!item)return;draft=item;
      form('fill',`<p class="source-note">${esc(item.source_url??'')}</p>`+(item.product_id?'':choose('shopIntakeProduct','whichProduct',[['','—'],...products.map(one=>[one.id,name(one)])]))
        +pick('shopIntakeFrom','from',[['laklak','laklak'],['china','china']],item.channel??'laklak')+input('shopIntakePack','pack',item.pack_qty??1,'inputmode="numeric"')
        +input('shopIntakePrice','priceIn',item.price_minor===null?'':item.price_minor/100,'inputmode="decimal"')+pick('shopIntakeCurrency','currency',[['TJS','TJS'],['CNY','CNY']],item.currency==='CNY'?'CNY':'TJS')+`<p class="form-hint">${esc(w('basisNote'))}</p>`
        +input('shopIntakeCargo','cargo',item.cargo_cost_minor===null?'':item.cargo_cost_minor/100,'inputmode="decimal"')
        +pick('shopIntakeStock','availability',[['in_stock','inStock'],['out_of_stock','outOfStock']],item.availability_state==='out_of_stock'?'out_of_stock':'in_stock')+file('shopIntakeProof','photo',PHOTO_TYPES.join(',')),'saveIntake','save','primary',()=>verbs.intake());},
    saveIntake:(_,control)=>run(control,async()=>{const price=value('shopIntakePrice'),cargo=value('shopIntakeCargo'),photo=photoFile('shopIntakeProof'),pack=Number(value('shopIntakePack'));
      if(price&&!minor(price)||cargo&&minor(cargo)===null||!Number.isInteger(pack)||pack<1)throw Object.assign(new Error('form'),{shopText:w('badPrice')});
      const evidence=photo?await upload('listing_capture',photo,fileKey(photo,'intake')):null,product=value('shopIntakeProduct');
      await write(`/intake/${draft.job_id}/resume`,{expected_revision:draft.revision,channel:value('shopIntakeFrom'),pack_qty:pack,availability_state:value('shopIntakeStock'),observed_at:new Date(Date.now()-60000).toISOString(),
        ...(price?{price_minor:minor(price),currency:value('shopIntakeCurrency'),price_basis:'normal_payable'}:{}),...(cargo?{cargo_cost_minor:minor(cargo)}:{}),...(product?{product_id:product}:{}),...(evidence?{evidence_ids:[...draft.evidence_ids,evidence]}:{})});
      notice(w('saved'));await verbs.intake();void ui.refresh();}),
    laklakSales:(arg='month')=>sheet(w('laklakSales'),()=>ui.api('/marketplace/laklak/summary'+(arg==='all'?'':'?period='+arg)),data=>{
      const metric=(label,shown)=>`<div class="metric"><div class="metric-top">${esc(w(label))}</div><div class="metric-value">${esc(shown)}</div></div>`,money=amount=>amount===null?w('unknown'):somoni(amount);
      const nav=`<div class="segmented is-chips" role="group"><button type="button" data-shop="laklakSales" data-arg="month" class="active" aria-pressed="true">${esc(w('laklakSummaryTab'))}</button><button type="button" data-shop="laklakFacts">${esc(w('laklakFactsTab'))}</button><button type="button" data-shop="laklakCommissions">${esc(w('laklakCommTab'))}</button></div>`;
      return `${nav}<div class="segmented is-chips" role="group">${[['today','today'],['week','week'],['month','month'],['all','allTime']].map(([key,label])=>`<button type="button" data-shop="laklakSales" data-arg="${key}" class="${key===arg?'active':''}" aria-pressed="${key===arg}">${esc(w(label))}</button>`).join('')}</div>
        <div class="grid metrics shop-metrics">${metric('sales',data.sale_count)}${metric('returns',data.return_count)}${metric('gross',money(data.gross_sales_minor))}${metric('fees',money(data.known_fees_minor))}${metric('settled',money(data.settlements_minor))}${arg==='all'?metric('receivable',money(data.receivable_minor)):''}</div>`;}),
    laklakFacts:()=>sheet(w('laklakSales'),()=>ui.api('/marketplace/laklak/facts?limit=50'),data=>{
      const nav=`<div class="segmented is-chips" role="group"><button type="button" data-shop="laklakSales" data-arg="month">${esc(w('laklakSummaryTab'))}</button><button type="button" data-shop="laklakFacts" class="active" aria-pressed="true">${esc(w('laklakFactsTab'))}</button><button type="button" data-shop="laklakCommissions">${esc(w('laklakCommTab'))}</button></div>`;
      return `${nav}${list((data.facts??[]).map(f=>`<div class="management-row"><strong>${esc(factKinds[f.fact_kind]??f.fact_kind)} · ${esc(f.external_key)}<small>${esc(date(f.event_at))}${f.sku?' · '+esc(f.sku):''}</small></strong><span class="pill">${esc(Number.isInteger(f.net_amount_minor)?somoni(f.net_amount_minor):Number.isInteger(f.gross_amount_minor)?somoni(f.gross_amount_minor):String(f.qty??'—'))}</span></div>`),'noFacts')}${problem}`;
    },{foot:button('addFact','newLaklakFact','primary')}),
    newLaklakFact:()=>form('addFact',choose('shopFactKind','factKind',[['sale','sales'],['return','returns'],['settlement','settled'],['fee','fees'],['intake','receive'],['stock','stock'],['listing','laklak']],'sale')+input('shopFactKey','factKey','','maxlength="120"')+input('shopFactQty','count','','inputmode="numeric"')+input('shopFactGross','factGross','','inputmode="decimal"')+input('shopFactFee','factFee','','inputmode="decimal"')+input('shopFactNet','factNet','','inputmode="decimal"')+file('shopFactDoc','factDoc',DOCS.join(',')),'saveLaklakFact','save','primary',()=>verbs.laklakFacts()),
    saveLaklakFact:(_,control)=>run(control,async()=>{const kind=value('shopFactKind'),k=value('shopFactKey'),doc=$('shopFactDoc')?.files?.[0],q=value('shopFactQty')?Number(value('shopFactQty')):null,g=value('shopFactGross')?minor(value('shopFactGross')):null,f=value('shopFactFee')?minor(value('shopFactFee')):null,n=value('shopFactNet')?signedMinor(value('shopFactNet')):null;
      if(k.length<2||!isDoc(doc)||(value('shopFactGross')&&g===null)||(value('shopFactFee')&&f===null)||(value('shopFactNet')&&n===null)||(q!==null&&(!Number.isInteger(q)||q<0)))throw Object.assign(new Error('form'),{shopText:w('badFact')});
      const evidence_ref=await upload('supplier_document',doc,fileKey(doc,'llfact'));
      await write('/marketplace/laklak/facts',{fact_kind:kind,external_key:k,channel:'laklak',currency:'TJS',...(q!==null?{qty:q}:{}),...(g!==null?{gross_amount_minor:g}:{}),...(f!==null?{fee_amount_minor:f}:{}),...(n!==null?{net_amount_minor:n}:{}),event_at:moment(),evidence_ref});
      notice(w('factSaved'));await verbs.laklakFacts();}),
    laklakCommissions:()=>sheet(w('laklakSales'),()=>ui.api('/marketplace/laklak/commission-profiles'),data=>{
      const nav=`<div class="segmented is-chips" role="group"><button type="button" data-shop="laklakSales" data-arg="month">${esc(w('laklakSummaryTab'))}</button><button type="button" data-shop="laklakFacts">${esc(w('laklakFactsTab'))}</button><button type="button" data-shop="laklakCommissions" class="active" aria-pressed="true">${esc(w('laklakCommTab'))}</button></div>`;
      return `${nav}${list((data.profiles??[]).map(p=>`<div class="management-row"><strong>${esc(p.profile_code)} · ${esc(p.category_key)}<small>${esc(date(p.effective_from))}${p.effective_to?' – '+esc(date(p.effective_to)):''}</small></strong><span class="pill">${esc(Number.isInteger(p.rate_bps)?(p.rate_bps/100)+'%':w('unknown'))}</span></div>`),'noCommissions')}${problem}`;
    },{foot:button('addCommission','newLaklakCommission','primary')}),
    newLaklakCommission:()=>form('addCommission',input('shopCommCode','profCode','','maxlength="64"')+input('shopCommCat','catKey','default','maxlength="64"')+input('shopCommRate','ratePct','','inputmode="decimal"')+pick('shopCommBasis','commBasis',[['gross_sale','basisGross'],['net_after_returns','basisNet'],['fixed_per_unit','basisFixed']],'gross_sale')+input('shopCommFrom','effectiveFrom',dayOf(Date.now()),'type="date"')+input('shopCommTo','effectiveTo','','type="date"')+file('shopCommDoc','commDoc',DOCS.join(',')),'saveLaklakCommission','save','primary',()=>verbs.laklakCommissions()),
    saveLaklakCommission:(_,control)=>run(control,async()=>{const code=value('shopCommCode'),cat=value('shopCommCat'),basis=value('shopCommBasis'),rawPct=value('shopCommRate').replace(',','.'),from=value('shopCommFrom'),to=value('shopCommTo'),doc=$('shopCommDoc')?.files?.[0];
      const bps=rawPct===''?null:/^\d{1,3}(\.\d{1,2})?$/.test(rawPct)?Math.round(Number(rawPct)*100):-1;
      if(code.length<2||cat.length<2||bps===-1||(bps!==null&&bps>10000)||!from||!isDoc(doc))throw Object.assign(new Error('form'),{shopText:w('badCommission')});
      const evidence_ref=await upload('supplier_document',doc,fileKey(doc,'llcomm'));
      const body={profile_code:code,category_key:cat,rate_bps:bps,basis,effective_from:new Date(from+'T00:00:00Z').toISOString(),...(to?{effective_to:new Date(to+'T23:59:00Z').toISOString()}:{}),evidence_ref};
      await write('/marketplace/laklak/commission-profiles',body,{action:'laklak.commission_profile',target:'laklak-commission-profile'});
      notice(w('commissionSaved'));await verbs.laklakCommissions();}),

    // ---------------------------------------------------------- A06.1 finance summary & CSV
    financeSummary:(arg='month:all')=>{const [period,channel]=arg.split(':');
      return sheet(w('financeSummaryTitle'),()=>ui.api(`/finance/shop-summary?period=${encodeURIComponent(period)}&channel=${encodeURIComponent(channel)}&currency=TJS`),data=>{
        const r=data.report??{},m=v=>Number.isInteger(v)?somoni(v):w('unknown');
        return `${viewChips('financeSummary',[['today','today'],['week','week'],['month','month']].map(([p,l])=>[`${p}:${channel}`,l]),arg)}${viewChips('financeSummary',[['all','chAll'],['laklak','laklak'],['china_aggregate','chChina']].map(([c,l])=>[`${period}:${c}`,l]),arg)}
          <div class="shop-lines">${line('revTotal',m(r.recognizedRevenueMinor))}${line('costTotal',m(r.recognizedCostMinor))}${line('netProfit',m(r.netProfitMinor),true)}${line('cashBal',m(r.cashBalanceMinor))}${line('liabTotal',m(r.liabilitiesMinor))}${line('invVal',m(r.inventoryValueMinor))}${data.unverified_proof_count?line('unverifiedProofs',String(data.unverified_proof_count)):''}</div>${problem}`;
      },{foot:button('downloadCsv','downloadFinanceCsv','primary',arg)});},
    downloadFinanceCsv:(arg,control)=>run(control,async()=>{const [period,channel]=(arg||'month:all').split(':');
      const {blob,disposition}=await ui.api(`/finance/export?period=${encodeURIComponent(period)}&channel=${encodeURIComponent(channel)}&currency=TJS`,{as:'file'});
      const nameMatch=/filename="([^"]+)"/.exec(disposition);const url=URL.createObjectURL(blob);
      const a=document.createElement('a');a.href=url;a.download=nameMatch?.[1]||`shop-finance-${period}-${channel}.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),60000);notice(w('csvDone'));}),

    // ---------------------------------------------------------- carriers directory
    carriers:(arg='0')=>sheet(w('carriersTitle'),()=>ui.api('/carrier-directory?offset=0&archive='+arg),data=>{carrierList=data.items??[];
      return `${viewChips('carriers',[['0','activeCarriers'],['1','archivedCarriers']],arg)}${list(carrierList.map(c=>row(c.provider_name,'carrier',{arg:c.id,glyph:'box',note:`${w(c.service_mode==='air'?'modeAir':'modeOrdinary')} · ${c.eta_min_days}–${c.eta_max_days} · ${inMoney(c.tariff_rate_minor,c.tariff_currency)}`,pill:c.status==='active'?w('works'):c.status==='draft'?w('draft'):w('shut'),tone:c.status==='active'?'green':'gray'})),'noCarriers')}
        <div class="management-list">${row(w('localitiesTitle'),'carrierLocalities',{glyph:'link'})}</div>${problem}`;
    },{foot:button('newCarrier','newCarrier','primary')}),
    newCarrier:()=>form('newCarrier',input('shopCarCode','carrierCode','','maxlength="48"')+input('shopCarName','carrierName','','maxlength="120"')+pick('shopCarMode','serviceMode',[['ordinary','modeOrdinary'],['air','modeAir']],'ordinary')+choose('shopCarBasis','billingBasis',[['weight_kg','basisKg'],['volume_m3','basisM3'],['max_weight_or_volume','basisMax'],['flat_parcel','basisFlat']],'weight_kg')+input('shopCarRate','tariffRate','','inputmode="decimal"')+pick('shopCarCur','currency',[['USD','USD'],['CNY','CNY'],['TJS','TJS']],'USD')+input('shopCarMin','etaMin','10','inputmode="numeric"')+input('shopCarMax','etaMax','18','inputmode="numeric"')+input('shopCarAddr','warehouseAddr','','maxlength="240"')+input('shopCarPhone','warehouseContact','','maxlength="120"'),'saveCarrier','save','primary',()=>verbs.carriers('0')),
    saveCarrier:(_,control)=>run(control,async()=>{const rate=minor(value('shopCarRate')),emin=Number(value('shopCarMin')),emax=Number(value('shopCarMax'));
      const body={provider_code:value('shopCarCode').toLowerCase(),provider_name:value('shopCarName'),service_mode:value('shopCarMode'),billing_basis:value('shopCarBasis'),tariff_rate_minor:rate,tariff_currency:value('shopCarCur'),eta_min_days:emin,eta_max_days:emax,pickup_warehouse_address:value('shopCarAddr'),pickup_contact:value('shopCarPhone')};
      if(!/^[a-z0-9][a-z0-9_-]{1,47}$/.test(body.provider_code)||body.provider_name.length<2||!rate||!Number.isInteger(emin)||!Number.isInteger(emax)||emin<1||emax<emin||body.pickup_warehouse_address.length<3||body.pickup_contact.length<3)throw Object.assign(new Error('form'),{shopText:w('badCarrier')});
      await write('/carrier-directory/drafts',body);notice(w('saved'));await verbs.carriers('0');}),
    carrier:arg=>{const item=carrierList.find(one=>one.id===arg);if(!item)return verbs.carriers('0');activeCarrier=item;
      const cov=list((item.coverage??[]).map(c=>`<div class="management-row"><strong>${esc(c.name_tj||c.name_ru)}<small>${esc(c.pickup_point_name)} · ${esc(c.pickup_point_address)}</small></strong><span class="pill ${c.active?'green':'gray'}">${esc(w(c.active?'works':'shut'))}</span></div>`),'noCoverage');
      const foot=item.status==='active'?button('disableCarrier','carrierDisable','danger'):button('activateCarrier','carrierActivate','primary');
      place(item.provider_name,`<div class="shop-page"><div class="shop-lines">${line('serviceMode',w(item.service_mode==='air'?'modeAir':'modeOrdinary'))}${line('tariffRate',inMoney(item.tariff_rate_minor,item.tariff_currency))}${line('warehouseAddr',item.pickup_warehouse_address)}</div>${part('coverageTitle',cov)}<div class="shop-buttons">${button('addCoverage','addCoverage','soft')}</div>${problem}</div>`,foot,()=>verbs.carriers('0'));},
    carrierActivate:()=>form('activateCarrier',file('shopCarDoc','carrierDoc',DOCS.join(','))+input('shopCarFrom','effectiveFrom',dayOf(Date.now()),'type="date"')+input('shopCarUntil','effectiveTo','','type="date"')+tick('shopCarLastMile','supportsLastMile',Boolean(activeCarrier?.supports_last_mile))+tick('shopSure','confirmTariff'),'saveCarrierActivate','activateCarrier','primary',()=>verbs.carrier(activeCarrier.id)),
    saveCarrierActivate:(_,control)=>run(control,async()=>{const doc=$('shopCarDoc')?.files?.[0],from=value('shopCarFrom'),until=value('shopCarUntil'),lastMile=Boolean($('shopCarLastMile')?.checked);
      if(!isDoc(doc)||!from||!$('shopSure')?.checked)throw Object.assign(new Error('form'),{shopText:w('badCarrier')});
      const evidence_ref=await upload('delivery_proof',doc,fileKey(doc,'caract'));
      await write(`/carrier-directory/${activeCarrier.id}/state`,{status:'active',expected_revision:activeCarrier.edit_revision,evidence_ref,confirmed_documented_tariff:true,verified_last_mile:lastMile,applicability:{effective_at:new Date(from+'T00:00:00Z').toISOString(),valid_until:until?new Date(until+'T23:59:00Z').toISOString():null}});
      notice(w('saved'));await verbs.carriers('0');}),
    carrierDisable:(_,control)=>run(control,async()=>{await write(`/carrier-directory/${activeCarrier.id}/state`,{status:'disabled',expected_revision:activeCarrier.edit_revision});notice(w('saved'));await verbs.carriers('0');}),
    addCoverage:()=>sheet(w('addCoverage'),()=>ui.api('/carrier-directory/route-localities'),data=>{const ops=(data.operational??[]).map(l=>[l.id,l.tj||l.ru]),custs=(data.customer??[]).map(l=>[l.id,l.tj||l.ru]);
      if(!ops.length||!custs.length)return {body:`<p class="source-note">${esc(w('noLocalitiesYet'))}</p>${button('addLocality','addLocality','soft')}`,foot:''};
      return {body:`<form class="shop-form">${choose('shopCovOp','opLocality',ops,ops[0][0])}${choose('shopCovCust','custLocality',custs,custs[0][0])}${input('shopCovName','pickupName','','maxlength="120"')}${input('shopCovAddr','pickupAddr','','maxlength="240"')}${input('shopCovFrom','effectiveFrom',dayOf(Date.now()),'type="date"')}${file('shopCovDoc','carrierDoc',DOCS.join(','))}${tick('shopCovLastMile','supportsLastMile',false)}${tick('shopSure','confirmPickup')}${problem}</form>`,foot:button('save','saveCoverage','primary')};
    },{back:()=>verbs.carrier(activeCarrier.id)}),
    saveCoverage:(_,control)=>run(control,async()=>{const op=value('shopCovOp'),cust=value('shopCovCust'),pn=value('shopCovName'),pa=value('shopCovAddr'),from=value('shopCovFrom'),lastMile=Boolean($('shopCovLastMile')?.checked),doc=$('shopCovDoc')?.files?.[0];
      if(!op||!cust||pn.length<2||pa.length<3||!from||!isDoc(doc)||!$('shopSure')?.checked)throw Object.assign(new Error('form'),{shopText:w('badCoverage')});
      const existing=(activeCarrier.coverage??[]).find(c=>c.locality_id===op);
      const evidence_ref=await upload('delivery_proof',doc,fileKey(doc,'carcov'));
      await write(`/carrier-directory/${activeCarrier.id}/coverage`,{expected_revision:existing?.edit_revision??0,carrier_version:activeCarrier.version,locality_id:op,delivery_locality_id:cust,evidence_ref,pickup_name:pn,pickup_address:pa,verified_last_mile:lastMile,confirmed_exact_pickup_and_locality:true,applicability:{effective_at:new Date(from+'T00:00:00Z').toISOString(),valid_until:null}});
      notice(w('saved'));await verbs.carriers('0');}),
    carrierLocalities:()=>sheet(w('localitiesTitle'),()=>ui.api('/carrier-directory/route-localities'),data=>list((data.operational??[]).map(l=>`<div class="management-row"><strong>${esc(l.tj)}<small>${esc(l.ru)}</small></strong><span class="pill gray">${esc(l.id)}</span></div>`),'noLocalities')+problem,{back:()=>verbs.carriers('0'),foot:button('addLocality','addLocality','primary')}),
    addLocality:()=>form('addLocality',input('shopLocCode','locCode','','maxlength="48"')+input('shopLocTj','locTj','','maxlength="120"')+input('shopLocRu','locRu','','maxlength="120"')+pick('shopLocType','regionType',[['city','city'],['district','district']],'city'),'saveLocality','save','primary',()=>verbs.carrierLocalities()),
    saveLocality:(_,control)=>run(control,async()=>{const body={code:value('shopLocCode').toLowerCase(),name_tj:value('shopLocTj'),name_ru:value('shopLocRu'),region_type:value('shopLocType')};
      if(!/^[a-z0-9_-]{2,48}$/.test(body.code)||!body.name_tj||!body.name_ru)throw Object.assign(new Error('form'),{shopText:w('badLocality')});
      await write('/carrier-directory/route-localities',body);notice(w('saved'));await verbs.carrierLocalities();}),

    // ---------------------------------------------------------- bundles & advisory replenishment
    bundles:()=>sheet(w('bundlesTitle'),()=>ui.api('/products'),data=>{products=data.products??[];
      return `<p class="source-note">${esc(w('pickProduct'))}</p>${list(products.map(p=>row(name(p),'bundleProduct',{arg:p.id,glyph:'bag',note:somoni(p.price_tjs_minor)})),'empty')}`;
    }),
    bundleProduct:arg=>sheet(w('bundlesTitle'),async()=>{const {product}=await ui.api('/products/'+arg),sku=main(product);
      if(!sku)return {product,sku:null,bundle:null};
      return {product,sku,bundle:await ui.api(`/skus/${sku.id}/bundle`)};},({product,sku,bundle})=>{
      if(!sku||!bundle)return {title:name(product),body:`<p class="source-note">${esc(w('noRecipe'))}</p>`};
      bundleTarget={product,skuId:sku.id,skuRev:bundle.sku_revision,tab:'bundle',data:bundle};
      const comps=bundle.composition?.components??[],pot=bundle.potential?.potentialAssemblyKits;
      return {title:name(product),body:`${viewChips('bundleSku',[['bundle','bundleTab'],['replenish','replenishTab']],'bundle')}
        ${Number.isInteger(pot)?`<div class="shop-lines">${line('potentialKits',String(pot),true)}</div><p class="source-note">${esc(w('potentialNote'))}</p>`:''}
        ${part('bundleRecipe',list(comps.map(c=>`<div class="management-row"><strong>${esc(c.skuId)}</strong><span class="pill">×${c.quantity}</span></div>`),'noRecipe'))}
        ${part('packHistory',list((bundle.pack_history??[]).map(h=>`<div class="management-row"><strong>${esc(date(h.intake_at))}<small>${esc(somoni(h.unit_cost_minor))}</small></strong><span class="pill">${h.qty_initial}</span></div>`),'noPacks'))}
        <div class="shop-buttons">${button('editRecipe','editBundle','soft')}</div>${problem}`,
        foot:comps.length?button('packNow','packKit','primary'):''};},{back:()=>verbs.bundles()}),
    bundleSku:(arg='bundle')=>{if(!bundleTarget)return verbs.bundles();bundleTarget.tab=arg;const id=bundleTarget.skuId;
      if(arg==='replenish'){return sheet(name(bundleTarget.product),()=>ui.api(`/skus/${id}/replenishment`),data=>{const s=data.suggestion??{};
        const lines=s.status==='ok'?`<div class="shop-lines">${line('positionQty',String(s.positionUnits))}${line('ropQty',String(s.ropUnits))}${line('targetQty',String(s.targetUnits))}${line('suggestedQty',String(s.boundedSuggestionQty),true)}</div>`:`<p class="source-note">${esc(w('unknown'))}</p>`;
        return `${viewChips('bundleSku',[['bundle','bundleTab'],['replenish','replenishTab']],'replenish')}${lines}<p class="source-note">${esc(w('advisoryNote'))}</p>`;},{back:()=>verbs.bundles()});}
      return sheet(name(bundleTarget.product),()=>ui.api(`/skus/${id}/bundle`),data=>{bundleTarget.skuRev=data.sku_revision;bundleTarget.data=data;
        const comps=data.composition?.components??[],pot=data.potential?.potentialAssemblyKits;
        return {body:`${viewChips('bundleSku',[['bundle','bundleTab'],['replenish','replenishTab']],'bundle')}
          ${Number.isInteger(pot)?`<div class="shop-lines">${line('potentialKits',String(pot),true)}</div><p class="source-note">${esc(w('potentialNote'))}</p>`:''}
          ${part('bundleRecipe',list(comps.map(c=>`<div class="management-row"><strong>${esc(c.skuId)}</strong><span class="pill">×${c.quantity}</span></div>`),'noRecipe'))}
          ${part('packHistory',list((data.pack_history??[]).map(h=>`<div class="management-row"><strong>${esc(date(h.intake_at))}<small>${esc(somoni(h.unit_cost_minor))}</small></strong><span class="pill">${h.qty_initial}</span></div>`),'noPacks'))}
          <div class="shop-buttons">${button('editRecipe','editBundle','soft')}</div>${problem}`,
          foot:comps.length?button('packNow','packKit','primary'):''};},{back:()=>verbs.bundles()});},
    editBundle:()=>{const cur=(bundleTarget?.data?.composition?.components??[]).map(c=>`${c.skuId}:${c.quantity}`).join('\n');
      form('editRecipe',area('shopBundleLines','recipeLines',cur,2000)+`<p class="form-hint">${esc(w('recipeHint'))}</p>`,'saveBundle','save','primary',()=>verbs.bundleSku('bundle'));},
    saveBundle:(_,control)=>run(control,async()=>{const lines=value('shopBundleLines').split('\n').map(l=>l.trim()).filter(Boolean);
      const components=lines.map(l=>{const [sku_id,qty]=l.split(':').map(x=>x.trim());return {sku_id,quantity:Number(qty)};});
      const ids=new Set(components.map(c=>c.sku_id));
      if(!components.length||components.length>20||ids.size!==components.length||(components.length===1&&components[0].quantity===1)||components.some(c=>c.sku_id===bundleTarget.skuId||!/^sku_[A-Za-z0-9_-]{22}$/.test(c.sku_id)||!Number.isInteger(c.quantity)||c.quantity<1||c.quantity>1000))throw Object.assign(new Error('form'),{shopText:w('badRecipe')});
      await write(`/skus/${bundleTarget.skuId}/bundle`,{expected_revision:bundleTarget.skuRev,components});notice(w('saved'));await verbs.bundleSku('bundle');}),
    packKit:()=>form('packNow',input('shopPackQty','packQty','1','inputmode="numeric"')+pick('shopPackLoc','warehouseLoc',[['dushanbe_warehouse','whDushanbe'],['china_warehouse','whChina']],'dushanbe_warehouse'),'savePackKit','packNow','primary',()=>verbs.bundleSku('bundle')),
    savePackKit:(_,control)=>run(control,async()=>{const qty=Number(value('shopPackQty'));if(!Number.isInteger(qty)||qty<1||qty>1000)throw Object.assign(new Error('form'),{shopText:w('badPack')});
      await unless('packShortage',write(`/skus/${bundleTarget.skuId}/stock-ledger/pack`,{pack_key:'pack_'+crypto.randomUUID().slice(0,12),kit_qty:qty,location:value('shopPackLoc'),occurred_at:moment()}));
      notice(w('packedOk'));await verbs.bundleSku('bundle');}),

    // ---------------------------------------------------------- marketing
    marketing:(arg='destinations')=>{
      if(arg==='materials'){return sheet(w('marketingTitle'),()=>ui.api('/marketing/materials'),data=>{mktMats=data.materials??[];
        return `${viewChips('marketing',[['destinations','destTab'],['materials','matTab'],['experiments','expTab']],'materials')}${list(mktMats.map(m=>{const st=m.state??m.status;return row(m.headline||m.creativeKey||m.creative_key,'material',{arg:m.id,glyph:'mega',note:`${m.locale} · v${m.version}`,pill:matStates[st]??st,tone:st==='READY'||st==='PUBLISHED'?'green':st==='BLOCKED'?'amber':'gray'});}),'noMaterials')}${problem}`;
      },{foot:button('addMaterial','newMaterial','primary')});}
      if(arg==='experiments'){return sheet(w('marketingTitle'),()=>ui.api('/reports/experiments'),data=>{mktExps=data.experiments??[];
        return `${viewChips('marketing',[['destinations','destTab'],['materials','matTab'],['experiments','expTab']],'experiments')}${list(mktExps.map(e=>row(e.hypothesis||e.id,'experimentOutcome',{arg:e.id,glyph:'chart',note:expKinds[e.experiment_kind]??e.experiment_kind,pill:expOutcomes[e.outcome_status]??e.outcome_status})),'noExperiments')}${problem}`;
      },{foot:button('evalExp','evaluateExperiment','primary')});}
      return sheet(w('marketingTitle'),()=>ui.api('/marketing/destinations'),data=>{mktDests=data.destinations??[];
        return `${viewChips('marketing',[['destinations','destTab'],['materials','matTab'],['experiments','expTab']],'destinations')}<p class="source-note">${esc(w(data.posting_enabled?'postingOn':'postingOff'))}</p>
          ${list(mktDests.map(d=>{const cap=d.capabilityState??d.capability_state;
            return `<div class="management-row shop-code"><strong>${esc(d.handle)}<small>${esc(d.platform)} · ${esc(d.provider)}</small></strong><span class="pill ${d.enabled&&cap==='VERIFIED'?'green':'amber'}">${esc(capStates[cap]??cap)}</span><div class="shop-buttons">${cap!=='VERIFIED'?button('verifyDest','toggleDest','soft',d.id+':verify'):d.enabled?button('pauseDest','toggleDest','soft',d.id+':pause'):button('enableDest','toggleDest','soft',d.id+':enable')}</div></div>`;}),'noDests')}${problem}`;
      },{foot:button('addDest','newDestination','primary')});},
    newDestination:()=>form('addDest',pick('shopDestPlat','platform',[['instagram','Instagram'],['telegram','Telegram']],'instagram')+pick('shopDestProv','provider',[['zernio','Zernio'],['telegram_channel','Telegram']],'zernio')+input('shopDestHandle','handle','','maxlength="80" placeholder="@hskai.shop"')+input('shopDestRef','extAccountRef','','maxlength="128"'),'saveDestination','save','primary',()=>verbs.marketing('destinations')),
    saveDestination:(_,control)=>run(control,async()=>{const body={platform:value('shopDestPlat'),provider:value('shopDestProv'),handle:value('shopDestHandle'),external_account_ref:value('shopDestRef')};
      if(body.handle.length<2||body.external_account_ref.length<2)throw Object.assign(new Error('form'),{shopText:w('badDest')});
      await write('/marketing/destinations',body);notice(w('saved'));await verbs.marketing('destinations');}),
    toggleDest:(arg,control)=>run(control,async()=>{const [id,act]=arg.split(':'),d=mktDests.find(x=>x.id===id);if(!d)return;
      const body={expected_revision:d.revision,...(act==='pause'?{enabled:false}:act==='enable'?{enabled:true}:{capability_state:'VERIFIED'})};
      await write(`/marketing/destinations/${id}/state`,body,act==='pause'?null:{action:'marketing.publish',target:id});notice(w('saved'));await verbs.marketing('destinations');}),
    newMaterial:()=>sheet(w('addMaterial'),()=>ui.api('/products'),data=>{products=data.products??[];
      return `<form class="shop-form">${input('shopMatKey','creativeKey','post-'+crypto.randomUUID().slice(0,6),'maxlength="64"')}${input('shopMatVer','matVersion','1','inputmode="numeric"')}${choose('shopMatProd','whichProduct',products.map(p=>[p.id,name(p)]),products[0]?.id??'')}${pick('shopMatLoc','matLocale',[['tg','TJ'],['ru','RU']],'tg')}${input('shopMatHead','headline','','maxlength="160"')}${area('shopMatBody','bodyCopy','',4000)}${problem}</form>`;
    },{back:()=>verbs.marketing('materials'),foot:button('save','saveMaterial','primary')}),
    saveMaterial:(_,control)=>run(control,async()=>{const key=value('shopMatKey').toLowerCase(),ver=Number(value('shopMatVer')||'1'),pid=value('shopMatProd'),head=value('shopMatHead'),copy=value('shopMatBody');
      if(!/^[a-z0-9][a-z0-9_-]{2,63}$/.test(key)||!Number.isInteger(ver)||ver<1||!pid||!head||!copy)throw Object.assign(new Error('form'),{shopText:w('badMaterial')});
      await write('/marketing/materials',{creative_key:key,version:ver,locale:value('shopMatLoc'),headline:head,body_copy:copy,media_refs:[],products:[{product_id:pid}]});notice(w('saved'));await verbs.marketing('materials');}),
    material:arg=>sheet(w('marketingTitle'),async()=>{const [pubs,dests]=await Promise.all([ui.api(`/marketing/materials/${arg}/publications`),ui.api('/marketing/destinations')]);
      mktDests=dests.destinations??[];activeMat=mktMats.find(x=>x.id===arg)??{id:arg};return {mat:activeMat,pubs:pubs.publications??[]};},({mat,pubs})=>{
      const readyDests=mktDests.filter(d=>d.enabled&&(d.capabilityState??d.capability_state)==='VERIFIED');
      const handleOf=id=>mktDests.find(d=>d.id===id)?.handle??id;
      return {title:mat.headline||mat.creativeKey||mat.creative_key||mat.id,body:`<p class="shop-request">${esc(mat.bodyCopy??mat.body_copy??'')}</p>${part('pubList',list(pubs.map(p=>{const did=p.destinationId??p.destination_id,blk=p.blockerCode??p.blocker_code,when=p.publishedAt||p.lastRevalidatedAt||p.scheduledFor||p.updated_at;
        return `<div class="management-row shop-code"><strong>${esc(handleOf(did||p.id))}<small>${esc(blk||(when?date(when):''))}</small></strong><span class="pill ${p.state==='PUBLISHED'?'green':p.state==='HELD'||p.state==='UNKNOWN'||p.state==='BLOCKED'?'amber':'gray'}">${esc(pubStates[p.state]??p.state)}</span><div class="shop-buttons">${['HELD','BLOCKED'].includes(p.state)?button('resumeHeld','continuePub','soft',p.id+':resume_held'):''}${p.state==='UNKNOWN'?button('reconcilePub','reconcilePubForm','soft',p.id):''}${['HELD','UNKNOWN','QUEUED','BLOCKED'].includes(p.state)?button('cancelPub','continuePub','soft',p.id+':cancel'):''}</div></div>`;}),'noPubs'))}${readyDests.length?'':`<p class="source-note">${esc(w('noVerifiedDests'))}</p>`}${problem}`,
        foot:readyDests.length?button('publishPost','publishMaterial','primary'):''};},{back:()=>verbs.marketing('materials')}),
    publishMaterial:()=>{const readyDests=mktDests.filter(d=>d.enabled&&(d.capabilityState??d.capability_state)==='VERIFIED');
      if(!readyDests.length)return say(w('noVerifiedDests'));
      form('publishPost',choose('shopPubDest','chooseDest',readyDests.map(d=>[d.id,`${d.handle} (${d.platform})`]),readyDests[0].id),'sendPublish','publishPost','primary',()=>verbs.material(activeMat.id));},
    sendPublish:(_,control)=>run(control,async()=>{const dest=value('shopPubDest');if(!dest)return;
      const body={material_id:activeMat.id,destination_ids:[dest]};
      await write('/marketing/publications',body,{action:'marketing.publish',target:activeMat.id}).catch(err=>{if(err?.status===409&&err.message!=='revision_conflict')throw Object.assign(new Error('form'),{shopText:w('pubBlocked')});throw err;});
      notice(w('pubQueued'));await verbs.material(activeMat.id);}),
    continuePub:(arg,control)=>run(control,async()=>{const [id,act]=arg.split(':'),body={action:act};
      await write(`/marketing/publications/${id}/continue`,body,act==='resume_held'?{action:'marketing.publish',target:id}:null).catch(err=>{if(err?.status===409&&err.message!=='revision_conflict')throw Object.assign(new Error('form'),{shopText:w('pubBlocked')});throw err;});
      notice(w('saved'));await verbs.material(activeMat.id);}),
    reconcilePubForm:arg=>{activePub=arg;form('reconcilePub',input('shopPubRec','pubReceipt','','maxlength="128"')+input('shopPubExtId','extPostId','','maxlength="128"')+input('shopPubUrl','extPostUrl','','type="url" maxlength="256" placeholder="https://"'),'savePubReconcile','save','primary',()=>verbs.material(activeMat.id));},
    savePubReconcile:(_,control)=>run(control,async()=>{const rec=value('shopPubRec'),pid=value('shopPubExtId'),url=value('shopPubUrl');
      if(!/^[A-Za-z0-9_.:-]{1,128}$/.test(rec)||!pid||pid.length>128||(url&&!/^https:\/\/\S+$/.test(url)))throw Object.assign(new Error('form'),{shopText:w('badPubReconcile')});
      await write(`/marketing/publications/${activePub}/continue`,{action:'reconcile_confirmed',zernio_receipt_ref:rec,external_post_id:pid,...(url?{external_post_url:url}:{})});
      notice(w('saved'));await verbs.material(activeMat.id);}),
    experimentOutcome:arg=>sheet(w('expOutcome'),()=>ui.api('/reports/campaign-outcomes/'+encodeURIComponent(arg)).catch(err=>{if(err.status===404)return null;throw err;}),data=>{
      const exp=mktExps.find(x=>x.id===arg),c=data?.counts;
      const lines=c?`<div class="shop-lines">${line('requests',String(c.requests??w('unknown')))}${line('convOrders',String(c.convertedRequests??w('unknown')))}${line('sales',String(c.sales??w('unknown')))}${line('returns',String(c.refunds??w('unknown')))}${Number.isInteger(c.revenueMinor)?line('revenue',somoni(c.revenueMinor)):''}${Number.isInteger(c.returnedMinor)?line('returnedSum',somoni(c.returnedMinor)):''}${Number.isInteger(c.costMinor)?line('costSum',somoni(c.costMinor)):''}</div>`:`<p class="source-note">${esc(w('noCampaignOutcome'))}</p>`;
      const notes=exp?`<div class="shop-lines">${line('expOutcome',expOutcomes[exp.outcome_status]??exp.outcome_status)}</div>${exp.limitations_note?part('limitation',`<p class="shop-request">${esc(exp.limitations_note)}</p>`):''}${exp.next_adjustment?part('nextStep',`<p class="shop-request">${esc(exp.next_adjustment)}</p>`):''}`:'';
      return `${lines}${notes}`;
    },{back:()=>verbs.marketing('experiments')}),
    evaluateExperiment:()=>sheet(w('evalExp'),()=>ui.api('/marketing/materials'),data=>{mktMats=data.materials??[];
      const okMats=mktMats.filter(m=>['READY','PUBLISHED'].includes(m.state??m.status));
      if(!okMats.length)return {body:`<p class="source-note">${esc(w('noApprovedMaterials'))}</p>`,foot:''};
      const defMat=okMats.find(m=>(m.version??1)>=2)??okMats[0];
      const d14=utcDay(Date.now()-14*24*HOUR),d8=utcDay(Date.now()-8*24*HOUR),d7=utcDay(Date.now()-7*24*HOUR),yest=utcDay(Date.now()-24*HOUR);
      return {body:`<form class="shop-form">${choose('shopExpKind','expKind',Object.entries(expKinds),'approved_copy_revision')}${choose('shopExpMat','expMaterial',okMats.map(m=>[m.id,`${m.headline||m.creativeKey||m.creative_key} (v${m.version})`]),defMat.id)}${input('shopExpBaseRev','baseRev','1','inputmode="numeric"')}${input('shopExpVarRev','varRev',String(Math.max(2,defMat.version??2)),'inputmode="numeric"')}${area('shopExpHyp','hypothesis','',500)}${input('shopExpBaseFrom','baseFrom',d14,`type="date" max="${yest}"`)}${input('shopExpBaseTo','baseTo',d8,`type="date" max="${yest}"`)}${input('shopExpVarFrom','varFrom',d7,`type="date" max="${yest}"`)}${input('shopExpVarTo','varTo',yest,`type="date" max="${yest}"`)}${input('shopExpBaseCost','baseCost','','inputmode="decimal"')}${input('shopExpVarCost','varCost','','inputmode="decimal"')}${input('shopExpApproval','approvalRef','','maxlength="128"')}${problem}</form>`,foot:button('evalExp','saveExperimentEval','primary')};
    },{back:()=>verbs.marketing('experiments')}),
    saveExperimentEval:(_,control)=>run(control,async()=>{const kind=value('shopExpKind'),mat=value('shopExpMat'),br=Number(value('shopExpBaseRev')),vr=Number(value('shopExpVarRev')),hyp=value('shopExpHyp'),bf=value('shopExpBaseFrom'),bt=value('shopExpBaseTo'),vf=value('shopExpVarFrom'),vt=value('shopExpVarTo'),bcRaw=value('shopExpBaseCost'),vcRaw=value('shopExpVarCost'),appRef=value('shopExpApproval');
      const bc=bcRaw?minor(bcRaw):0,vc=vcRaw?minor(vcRaw):0;
      if(!expKinds[kind]||!mat||!Number.isInteger(br)||br<1||!Number.isInteger(vr)||vr<=br||hyp.length<10||!bf||!bt||!vf||!vt||bf>bt||vf>vt||(bcRaw&&bc===null)||(vcRaw&&vc===null)||((bc>0||vc>0)&&!appRef))throw Object.assign(new Error('form'),{shopText:w('badExp')});
      const body={experimentKind:kind,materialId:mat,baselineRevision:br,variantRevision:vr,hypothesis:hyp,baselineStart:new Date(bf+'T00:00:00.000Z').toISOString(),baselineEnd:new Date(bt+'T23:59:59.000Z').toISOString(),variantStart:new Date(vf+'T00:00:00.000Z').toISOString(),variantEnd:new Date(vt+'T23:59:59.000Z').toISOString(),...(bcRaw?{baselineCostTjsMinor:bc}:{}),...(vcRaw?{variantCostTjsMinor:vc}:{}),...(appRef?{ownerApprovalRef:appRef}:{})};
      await write('/reports/experiments/evaluate',body).catch(err=>{if(err?.status===422){throw Object.assign(new Error('form'),{shopText:expErrors[err.message]||w('badExp')});}throw err;});
      notice(w('expSaved'));await verbs.marketing('experiments');}),

    // ---------------------------------------------------------- recommendation rules (complementary pairs)
    recommendations:()=>sheet(w('recTitle'),()=>ui.api('/recommendations/reviewed-complementary'),data=>{recData=data;
      return `${list((data.links??[]).map(l=>`<div class="management-row shop-code"><strong>${esc(l.source_title)} → ${esc(l.complement_title)}<small>${esc(relKinds[l.relation]??l.relation)}</small></strong><span class="pill ${l.active&&l.reviewed?'green':'gray'}">${esc(w(l.active&&l.reviewed?'verified':'shut'))}</span>${l.active?`<div class="shop-buttons">${button('disableRec','disableComplement','soft',l.id)}</div>`:''}</div>`),'noRecs')}${problem}`;
    },{foot:button('addRec','newComplement','primary')}),
    newComplement:()=>{const prods=(recData?.products??[]).map(p=>[p.id,p.tj||p.ru]);
      form('addRec',choose('shopRecSrc','srcProduct',prods,prods[0]?.[0]??'')+choose('shopRecComp','compProduct',prods,prods[1]?.[0]??prods[0]?.[0]??'')+choose('shopRecRel','relationKind',[['workbook_pair','relWorkbook'],['writing_practice','relWriting'],['flashcards_pair','relFlashcards'],['audio_companion','relAudio'],['study_bundle_addon','relBundle']],'workbook_pair')+file('shopRecDoc','recDoc',DOCS.join(','))+tick('shopSure','confirmLearning'),'saveComplement','save','primary',()=>verbs.recommendations());},
    saveComplement:(_,control)=>run(control,async()=>{const src=value('shopRecSrc'),comp=value('shopRecComp'),rel=value('shopRecRel'),doc=$('shopRecDoc')?.files?.[0];
      if(!src||!comp||src===comp||!rel||!isDoc(doc)||!$('shopSure')?.checked)throw Object.assign(new Error('form'),{shopText:w('badRec')});
      const existing=(recData?.links??[]).find(l=>l.source===src&&l.complement===comp);
      const evidence_ref=await upload('supplier_document',doc,fileKey(doc,'comp'));
      await write('/recommendations/reviewed-complementary',{state:'active',source:src,complement:comp,expected_revision:existing?.revision??0,relation:rel,evidence_ref,confirmed_learning_relevance:true});
      notice(w('saved'));await verbs.recommendations();}),
    disableComplement:(arg,control)=>run(control,async()=>{const l=(recData?.links??[]).find(x=>x.id===arg);if(!l)return;
      await write('/recommendations/reviewed-complementary',{state:'inactive',source:l.source,complement:l.complement,expected_revision:l.revision});notice(w('saved'));await verbs.recommendations();}),

    // ---------------------------------------------------------- P7 rewards
    rewards:()=>sheet(w('rewardsTitle'),()=>ui.api('/rewards/campaigns'),data=>{rewardList=data.campaigns??[];
      return `<p class="source-note">${esc(w(data.rewards_enabled?'rewardsOn':'rewardsOff'))}</p>${list(rewardList.map(c=>row(c.title_tj||c.title_ru,'reward',{arg:c.id,glyph:'shield',note:`${rwKinds[c.campaign_kind]??c.campaign_kind} · ${c.granted_count??c.grants_issued??0}/${c.max_grants}`,pill:rwStates[c.state]??c.state,tone:c.state==='ACTIVE'?'green':c.state==='PAUSED'?'amber':'gray'})),'noRewards')}
        <div class="shop-buttons">${button('reconcileClaim','reconcileClaim','soft')}</div>${problem}`;
    },{foot:button('addReward','newReward','primary')}),
    newReward:()=>form('addReward',pick('shopRwKind','rewardKind',[['per_unit_pro_qr','kindProQr'],['milestone_laklak_coupon','kindMilestone']],'per_unit_pro_qr')+input('shopRwTj','titleTj','','maxlength="160"')+input('shopRwRu','titleRu','','maxlength="160"')+input('shopRwSumTj','summaryTj','','maxlength="300"')+input('shopRwSumRu','summaryRu','','maxlength="300"')+choose('shopRwBenType','benefitType',[['pro_days','benProDays'],['pro_discount_pct','benProPct'],['laklak_coupon','benLaklak']],'pro_days')+input('shopRwBenVal','benefitVal','14','inputmode="numeric"')+input('shopRwMile','milestoneCode','','maxlength="64" placeholder="streak:7 / xp:1000 / level:hsk1"')+choose('shopRwElig','eligRule',[['new_or_free','eligNewFree'],['all_verified_accounts','eligAll'],['milestone_verified','eligMilestone']],'new_or_free')+input('shopRwMax','maxGrants','50','inputmode="numeric"')+input('shopRwBudget','budgetSum','100','inputmode="decimal"')+input('shopRwUnit','unitCostSum','2','inputmode="decimal"')+input('shopRwFrom','effectiveFrom',dayOf(Date.now()),'type="date"')+input('shopRwUntil','effectiveTo',dayOf(Date.now()+30*24*HOUR),'type="date"')+file('shopRwDoc','rewardDoc',DOCS.join(',')),'saveReward','save','primary',()=>verbs.rewards()),
    saveReward:(_,control)=>run(control,async()=>{const kind=value('shopRwKind'),bt=value('shopRwBenType'),mc=value('shopRwMile'),tj=value('shopRwTj'),ru=value('shopRwRu'),stj=value('shopRwSumTj'),sru=value('shopRwSumRu'),elig=value('shopRwElig'),doc=$('shopRwDoc')?.files?.[0],bv=Number(value('shopRwBenVal')),mg=Number(value('shopRwMax')),bud=minor(value('shopRwBudget')),uc=minor(value('shopRwUnit')),f=value('shopRwFrom'),u=value('shopRwUntil');
      const kindOk=(kind==='per_unit_pro_qr'&&(bt==='pro_days'||bt==='pro_discount_pct'))||(kind==='milestone_laklak_coupon'&&bt==='laklak_coupon'&&mc.length>=2);
      if(!kindOk||tj.length<2||ru.length<2||stj.length<2||sru.length<2||!Number.isInteger(bv)||bv<1||!Number.isInteger(mg)||mg<1||!bud||!uc||uc>bud||!f||!u||f>=u||!isDoc(doc))throw Object.assign(new Error('form'),{shopText:w('badReward')});
      const evidence_ref=await upload('supplier_document',doc,fileKey(doc,'rwcamp'));
      await write('/rewards/campaigns',{campaign_kind:kind,title_tj:tj,title_ru:ru,benefit_summary_tj:stj,benefit_summary_ru:sru,benefit_type:bt,benefit_value:bv,...(mc?{milestone_code:mc}:{}),eligibility_rule:elig,max_grants:mg,budget_tjs_minor:bud,unit_cost_tjs_minor:uc,valid_from:new Date(f+'T00:00:00Z').toISOString(),valid_until:new Date(u+'T23:59:00Z').toISOString(),evidence_ref});
      notice(w('saved'));await verbs.rewards();}),
    reward:arg=>{const c=rewardList.find(x=>x.id===arg);if(!c)return verbs.rewards();activeReward=c;
      const btns=[c.state!=='ACTIVE'&&c.state!=='ENDED'?button('activateReward','rewardState','primary',c.id+':ACTIVE'):'',c.state==='ACTIVE'?button('pauseReward','rewardState','soft',c.id+':PAUSED'):'',c.state!=='ENDED'?button('endReward','rewardState','danger',c.id+':ENDED'):'',c.campaign_kind==='per_unit_pro_qr'?button('mintCodes','mintCodes','soft'):button('loadCoupons','loadCoupons','soft')].filter(Boolean).join('');
      place(c.title_tj||c.title_ru,`<div class="shop-page"><div class="shop-lines">${line('rewardKind',rwKinds[c.campaign_kind]??c.campaign_kind)}${line('benefitVal',String(c.benefit_value))}${line('maxGrants',`${c.granted_count??c.grants_issued??0} / ${c.max_grants}`)}${line('budgetSum',somoni(c.budget_tjs_minor))}</div><div class="shop-buttons">${btns}</div>${problem}</div>`,'',()=>verbs.rewards());},
    rewardState:(arg,control)=>run(control,async()=>{const [id,st]=arg.split(':'),c=rewardList.find(x=>x.id===id);if(!c)return;
      const body={expected_revision:c.revision,state:st,...(st==='ACTIVE'?{owner_approval_ref:'panel_passkey:'+id}:{})};
      await write(`/rewards/campaigns/${id}/state`,body,st==='ACTIVE'?{action:'rewards.campaign_activate',target:id}:null);notice(w('saved'));await verbs.rewards();}),
    mintCodes:()=>form('mintCodes',input('shopMintCount','mintCount','10','inputmode="numeric"'),'saveMintCodes','mintCodes','primary',()=>verbs.reward(activeReward.id)),
    saveMintCodes:(_,control)=>run(control,async()=>{const count=Number(value('shopMintCount'));if(!Number.isInteger(count)||count<1||count>100)throw Object.assign(new Error('form'),{shopText:w('badPack')});
      const res=await write(`/rewards/campaigns/${activeReward.id}/unit-codes`,{count});
      place(w('mintedCodes'),`<div class="shop-page">${list((res.codes??[]).map(x=>`<div class="management-row"><strong>${esc(x.rawCode??x.code??x.id)}${x.rawCode?`<small>${esc(x.id)}</small>`:''}</strong></div>`),'noCodes')}</div>`,'',()=>verbs.reward(activeReward.id));}),
    loadCoupons:()=>form('loadCoupons',area('shopCouponLines','couponLines','',4000)+input('shopCouponUntil','effectiveTo',dayOf(Date.now()+60*24*HOUR),'type="date"')+file('shopCouponDoc','rewardDoc',DOCS.join(',')),'saveCoupons','save','primary',()=>verbs.reward(activeReward.id)),
    saveCoupons:(_,control)=>run(control,async()=>{const codes=value('shopCouponLines').split('\n').map(x=>x.trim()).filter(Boolean),until=value('shopCouponUntil'),doc=$('shopCouponDoc')?.files?.[0];
      if(!codes.length||codes.length>200||codes.some(x=>x.length<4||x.length>80)||!until||!isDoc(doc))throw Object.assign(new Error('form'),{shopText:w('badCoupons')});
      const evidence_ref=await upload('supplier_document',doc,fileKey(doc,'rwcoup'));
      await write(`/rewards/campaigns/${activeReward.id}/coupons`,{coupons:codes,evidence_ref,valid_until:new Date(until+'T23:59:00Z').toISOString()});notice(w('couponsLoaded'));await verbs.reward(activeReward.id);}),
    reconcileClaim:()=>form('reconcileClaim',input('shopClaimId','claimCodeId','','maxlength="64" placeholder="pqc_..."')+pick('shopClaimRes','expOutcome',[['confirm_granted','claimConfirm'],['release_not_granted','claimRelease']],'confirm_granted')+input('shopClaimGrant','parentGrantRef','','maxlength="160"'),'saveReconcileClaim','save','primary',()=>verbs.rewards()),
    saveReconcileClaim:(_,control)=>run(control,async()=>{const id=value('shopClaimId'),res=value('shopClaimRes'),ref=value('shopClaimGrant');
      if(!/^pqc_[A-Za-z0-9_-]{6,60}$/.test(id)||(res==='confirm_granted'&&ref.length<3))throw Object.assign(new Error('form'),{shopText:w('badClaim')});
      await write(`/rewards/unit-claims/${id}/reconcile`,{resolution:res,...(ref?{parent_grant_ref:ref}:{})});notice(w('saved'));await verbs.rewards();}),

    // ---------------------------------------------------------- customer feedback & insights
    feedback:(arg='episodes')=>sheet(w('feedbackTitle'),async()=>{const [cfg,ep,ins]=await Promise.all([ui.api('/feedback/config'),ui.api('/feedback/episodes'),ui.api('/feedback/insights')]);fbEpisodes=ep.episodes??[];return {cfg:cfg.config,ep:fbEpisodes,ins:ins.insights??[]};},({cfg,ep,ins})=>{
      const top=`<div class="management-row"><strong>${esc(w(cfg?.enabled?'feedbackOn':'feedbackOff'))}</strong>${button('toggleFeedback','toggleFeedback','soft',cfg?.enabled?'0':'1')}</div>${viewChips('feedback',[['episodes','epTab'],['insights','insTab']],arg)}`;
      if(arg==='insights')return {body:`${top}${list(ins.map(i=>`<div class="management-row"><strong>${esc(i.topic)}<small>${esc(i.summary)}</small></strong><span class="pill gray">${i.sample_size}</span></div>`),'noInsights')}${problem}`,foot:button('addInsight','newInsight','primary')};
      return {body:`${top}${list(ep.map(e=>row(`${e.purchase_kind} · ${e.channel}`,'feedbackEpisode',{arg:e.id,glyph:'mega',note:fbReplyCats[e.reply_category]||date(e.abandoned_at),pill:e.state})),'noEpisodes')}${problem}`,foot:''};}),
    toggleFeedback:(arg,control)=>run(control,async()=>{await write('/feedback/config',{enabled:arg==='1'},null,'PATCH');notice(w('saved'));await verbs.feedback('episodes');}),
    feedbackEpisode:arg=>{activeEpisode=fbEpisodes.find(x=>x.id===arg);if(!activeEpisode)return verbs.feedback('episodes');
      form('replyEpisode',`<div class="shop-lines">${line('from',activeEpisode.channel)}${line('deliveryPhase',activeEpisode.state)}</div>`+choose('shopFbCat','replyCat',Object.entries(fbReplyCats),activeEpisode.reply_category||'price_unclear')+input('shopFbNote','replyNote','','maxlength="400"')+choose('shopFbSuppress','suppressReason',Object.entries(fbSuppressReasons),'opted_out')+`<div class="shop-buttons">${button('suppressEpisode','suppressEpisode','danger')}</div>`,'saveEpisodeReply','save','primary',()=>verbs.feedback('episodes'));},
    saveEpisodeReply:(_,control)=>run(control,async()=>{const cat=value('shopFbCat'),note=value('shopFbNote');if(!fbReplyCats[cat])return;
      await write(`/feedback/episodes/${activeEpisode.id}/reply`,{reply_category:cat,...(note?{reply_note:note}:{})});notice(w('saved'));await verbs.feedback('episodes');}),
    suppressEpisode:(_,control)=>run(control,async()=>{const reason=value('shopFbSuppress')||'opted_out';
      await write(`/feedback/episodes/${activeEpisode.id}/suppress`,{reason:fbSuppressReasons[reason]?reason:'opted_out'});notice(w('saved'));await verbs.feedback('episodes');}),
    newInsight:()=>form('addInsight',pick('shopInsKind','evKind',[['observed_behavior','evObserved'],['voluntary_motivation','evVoluntary'],['hypothesis','evHypothesis']],'observed_behavior')+input('shopInsTopic','topic','','maxlength="120"')+area('shopInsSum','summaryText','',1000)+input('shopInsSample','sampleSize','5','inputmode="numeric"')+input('shopInsLimit','limitNote','','maxlength="500"')+input('shopInsAct','proposedAction','','maxlength="400"'),'saveInsight','save','primary',()=>verbs.feedback('insights')),
    saveInsight:(_,control)=>run(control,async()=>{const t=value('shopInsTopic'),s=value('shopInsSum'),n=Number(value('shopInsSample')),lim=value('shopInsLimit'),a=value('shopInsAct');
      if(t.length<3||s.length<5||!Number.isInteger(n)||n<0||(n<20&&lim.length<5))throw Object.assign(new Error('form'),{shopText:w('badInsight')});
      await write('/feedback/insights',{evidence_kind:value('shopInsKind'),topic:t,summary:s,sample_size:n,...(lim?{limitations_note:lim}:{}),...(a?{proposed_action:a}:{})});notice(w('saved'));await verbs.feedback('insights');}),

    // ---------------------------------------------------------- Telegram alert channel, quotas, reports & audit history
    opsReports:(arg='channel')=>{
      const tabs=[['channel','tgTab'],['quotas','quotaTab'],['report','repTab'],['audit','auditTab']];
      if(arg==='audit'){return sheet(w('opsTitle'),()=>ui.api('/operations/history?view=audit'),data=>`${viewChips('opsReports',tabs,'audit')}${list((data.items??[]).map(item=>`<div class="management-row"><strong>${esc(auditCats[item.category]??item.category)}<small>${esc(date(item.created_at))}</small></strong><span class="pill ${['allowed','applied'].includes(item.outcome)?'green':['denied','rejected'].includes(item.outcome)?'red':'amber'}">${esc(auditOutcomes[item.outcome]??item.outcome)}</span></div>`),'noAudit')}${problem}`);}
      if(arg==='quotas'){return sheet(w('opsTitle'),()=>ui.api('/reports/quotas'),data=>`${viewChips('opsReports',tabs,'quotas')}${list((data.quotas??[]).map(q=>`<div class="management-row"><strong>${esc(q.resourceKind??q.resource_kind)}<small>${esc(String(q.measuredValue??q.measured_value??'—'))} / ${esc(String(q.limitValue??q.limit_value??'—'))} ${esc(q.unit||'')}</small></strong><span class="pill ${q.status==='ok'?'green':'amber'}">${esc(q.status||'ok')}</span></div>`),'noQuotas')}${problem}`,{foot:button('addQuota','newQuota','primary')});}
      if(arg==='report'){const yest=dushanbeDay(Date.now()-24*HOUR);return sheet(w('opsTitle'),()=>ui.api('/operations/history?view=reports').catch(()=>({items:[]})),data=>`${viewChips('opsReports',tabs,'report')}<form class="shop-form">${pick('shopRepGrain','repGrain',[['daily','grainDaily'],['weekly','grainWeekly'],['monthly','grainMonthly']],'daily')}${input('shopRepDate','repDate',yest,`type="date" max="${yest}"`)}<p class="form-hint">${esc(w('repCompletedHint'))}</p>${problem}</form><div id="shopRepOut"></div>${part('repHistory',list((data.items??[]).map(r=>`<div class="management-row"><strong>${esc(repGrains[r.grain]??r.grain)} · ${esc(r.period_key)}<small>${esc(date(r.generated_at))}</small></strong><span class="pill ${r.completeness==='complete'?'green':'amber'}">${esc(repCompleteness[r.completeness]??r.completeness)}</span></div>`),'noRepHistory'))}`,{foot:button('genReport','runReviewedReport','primary')});}
      return sheet(w('opsTitle'),()=>ui.api('/reports/telegram-channel'),data=>{const ch=data.channel;
        return `${viewChips('opsReports',tabs,'channel')}${ch?`<div class="shop-lines">${line('tgChatId',ch.chat_hint)}${line('quietStart',String(ch.quiet_start_hour_local))}${line('quietEnd',String(ch.quiet_end_hour_local))}</div>`:`<p class="source-note">${esc(w('tgNotSet'))}</p>`}
          <form class="shop-form">${input('shopTgChat','tgChatId','','maxlength="64"')}${input('shopTgStart','quietStart',String(ch?.quiet_start_hour_local??22),'inputmode="numeric"')}${input('shopTgEnd','quietEnd',String(ch?.quiet_end_hour_local??8),'inputmode="numeric"')}${problem}</form>`;
      },{foot:button('save','saveTgChannel','primary')});},
    saveTgChannel:(_,control)=>run(control,async()=>{const chat=value('shopTgChat'),s=Number(value('shopTgStart')),e=Number(value('shopTgEnd'));
      if(chat.length<3||!Number.isInteger(s)||s<0||s>23||!Number.isInteger(e)||e<0||e>23)throw Object.assign(new Error('form'),{shopText:w('badTg')});
      await write('/reports/telegram-channel',{telegramChatId:chat,quietStartHourLocal:s,quietEndHourLocal:e});notice(w('saved'));await verbs.opsReports('channel');}),
    newQuota:()=>form('addQuota',choose('shopQtKind','resKind',[['worker_requests','worker_requests'],['d1_storage','d1_storage'],['d1_reads','d1_reads'],['r2_storage','r2_storage'],['job_queue','job_queue'],['agent_health','agent_health'],['backup_freshness','backup_freshness']],'d1_storage')+input('shopQtVal','measuredVal','','inputmode="decimal"')+input('shopQtLim','limitVal','','inputmode="decimal"')+input('shopQtUnit','unitLabel','MB','maxlength="32"'),'saveQuota','save','primary',()=>verbs.opsReports('quotas')),
    saveQuota:(_,control)=>run(control,async()=>{const v=value('shopQtVal')?Number(value('shopQtVal').replace(',','.')):null,l=value('shopQtLim')?Number(value('shopQtLim').replace(',','.')):null,u=value('shopQtUnit');
      if(!u||(v!==null&&(!Number.isFinite(v)||v<0))||(l!==null&&(!Number.isFinite(l)||l<=0)))throw Object.assign(new Error('form'),{shopText:w('badQuota')});
      await write('/reports/quotas',{resourceKind:value('shopQtKind'),measuredValue:v,limitValue:l,unit:u});notice(w('saved'));await verbs.opsReports('quotas');}),
    runReviewedReport:(_,control)=>run(control,async()=>{const res=await write('/reports/generate-reviewed',{grain:value('shopRepGrain'),date:value('shopRepDate')});
      const r=res.report??{},s=r.sales??{},box=$('shopRepOut');if(box)box.innerHTML=`<div class="shop-lines">${line('repDate',r.period_key||'')}${line('deliveryPhase',repCompleteness[r.completeness]??r.completeness??'')}${line('viewsCount',String(s.productViews??0))}${line('requests',String(s.requestsCreated??0))}${line('sales',String(s.verifiedSalesCount??0))}${Number.isInteger(s.verifiedRevenueTjsMinor)?line('revenue',somoni(s.verifiedRevenueTjsMinor)):''}</div>`;notice(w('repReady'));}),
  };
  document.addEventListener('click',event=>{const control=event.target.closest('[data-shop]');if(!control||control.disabled||!ui.active())return;void verbs[control.dataset.shop]?.(control.dataset.arg,control);});
  document.addEventListener('change',event=>{if(!ui.active()||!event.target.closest?.('.shop-form'))return;say('');if(event.target.matches('.shop-file'))chosen(event.target);});
  document.addEventListener('submit',event=>{if(event.target.matches('.shop-form'))event.preventDefault();});
  document.addEventListener('input',event=>{if(event.target.id==='shopFind'&&ui.active()){query=event.target.value.trim().toLocaleLowerCase('ru');redrawList();}else if(['shopBankSum','shopBankTime'].includes(event.target.id))forecast();});
  return {
    productList,orderList,waitingOrders,open:(verb,arg,control)=>verbs[verb]?.(arg,control),
    reset(){life++;warning=null;for(const held of pictures.values())held.then(({url})=>URL.revokeObjectURL(url),()=>{});pictures=new Map();attempts=new Map();products=[];categories=[];open=null;made=null;jobs=[];drafts=[];draft=null;orders=[];finished=null;orderView='requests';order=null;shipment=null;parcel=null;returned=[];returnCase=null;letters=[];letter=null;reopen=null;paying=null;refundTo=null;methods=[];sellerTerms=null;limit=null;book=null;worked=null;carrierList=[];activeCarrier=null;bundleTarget=null;mktDests=[];mktMats=[];mktExps=[];activeMat=null;activePub=null;recData=null;rewardList=[];activeReward=null;fbEpisodes=[];activeEpisode=null;query='';filter='all';retry=null;},
  };
};
})();
