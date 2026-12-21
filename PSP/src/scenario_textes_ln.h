/* MAKILA PSP — Première partie : Kivunda, juillet 2012 (8 missions).
   Textes en LINGALA, même ordre EXACT que REPLIQUES_FR (src/scenario_textes.h), même enum R_...

   ATTENTION : TRADUCTION PROPOSÉE PAR L'IA. À RELIRE ET CORRIGER PAR DEV (LOCUTEUR LINGALA)
   AVANT TOUTE PUBLICATION. Lingala oral de Kinshasa / de l'Est, sans tons (police sans ɛ/ɔ ni accents tonaux :
   ɛ écrit e, ɔ écrit o). Noms propres, dates, « M23 », « FARDC » inchangés.

   Les 10 lignes dont l'IA est le moins sûre (à vérifier en priorité) :
    1. R_M1_ECRAN1  "SANZA YA NSAMBO 2012"           : « juillet » ; « yuli » ou « juillet » plus courant ?
    2. R_M1_ECRAN2  "TERITWARE YA RUTSHURU"          : orthographe de « territoire » en lingala.
    3. R_M2_ECRAN.. "Misio N : ..."                  : « misio » (sens église) ou garder « Mission » ?
    4. R_INTRO_05   "lokoso ya bato"                 : « convoitises » ; « lokoso » assez clair ?
    5. R_INTRO_11   "basoda bazali moke, bakoki lisusu te" : « l'armée est débordée ».
    6. R_M3_OBJ2    "ebende na yango"                : « blindage » rendu par « son fer ».
    7. R_M4_K7      "Mbeta moko ya crosse"            : « coup de crosse ».
    8. R_M7_OBJ3 / R_M8_ECRAN "ngomba / esika ya bosangani" : « regroupement ».
    9. R_S1_5       "botika te kombo na ngai ebunga"  : « ne laissez pas mon nom disparaître ».
   10. R_M8_K8      "Armée ezali na posa ..."         : « Armée » ou « mampinga » / « basoda » ?
*/
#ifndef SCENARIO_TEXTES_LN_H
#define SCENARIO_TEXTES_LN_H

#include "scenario_textes.h"

static const Replique REPLIQUES_LN[NB_REPLIQUES] = {
	/* Intro historique */
	{0, "Na motema ya Afrika ezali na mboka moko monene :"},
	{0, "Republiki Demokratiki ya Kongo."},
	{0, "Cuivre, cobalt, wolo, diamant, coltan... Mabele ezali na bomengo."},
	{0, "Na mokolo ya 30 juin 1960, Kongo ezwi lipanda."},
	{0, "Bato bazali kolota bonsomi, lokumu mpe lobi ya malamu."},
	{0, "Kasi bomengo yango ebendaka lokoso ya bato."},
	{0, "Na ngambo ya Est, bituluku ya mandoki babundaka mpo na mabele."},
	{0, "Bato babomami. Bamboka etumbami. Mabota ekabwani."},
	{0, "Bamama bazali kobenga bana na bango, moto moko te ayanoli."},
	{0, "Batata bakendaka kobatela bato na bango, mpe bazongaka te."},
	{0, "Na 2012, botomboki ya sika ebimi : M23."},
	{0, "Na bamboka ya mosika, basoda bazali moke, bakoki lisusu te."},
	{0, "Soki moto moko te ayei, mwana mboka asengeli kopona :"},
	{0, "kokima mpo na bomoi na ye... to kotikala kobatela bato na ye."},
	/* Mission 1 */
	{0, "SANZA YA NSAMBO 2012"},
	{0, "TERITWARE YA RUTSHURU - KIVUNDA"},
	{0, "M23 ekoti na mboka."},
	{0, "Patrick, mibu 20, azali soda te. Kasi akokima te."},
	{0, "Bundela bomoi na yo na eloko nyonso okomona"},
	{0, "Zwa fusil ya mobundi oyo akwei"},
	{0, "Bengana babundi ya liboso ya M23"},
	{"Patrick", "Bakoti na Kivunda... Mama, bombana !"},
	{"Mwana mboka", "Patrick ! Bazali kobeta masasi na bato nyonso !"},
	{"Patrick", "Botikala sima na ngai ! Bopalangana te !"},
	{"Mwasi ya mboka", "Patrick, tozali kolanda yo ! Kotika biso te !"},
	{"Patrick", "Bazali kotia motema na ngai... Nakoki lisusu kozonga sima te."},
	/* Mission 2 */
	{0, "Misio 2 : Kobatela bato ya mboka"},
	{0, "Kamba bato ya mboka tii na kelasi"},
	{0, "Tikala na esika : batela mabota"},
	{0, "Kotika te babundi bakoma epai ya mabota"},
	{"Mwana mboka", "Kelasi ! Bifelo na yango ezali makasi, tokoki kotelema kuna !"},
	{"Patrick", "Merveille, Junior, Grâce ! Boya, bosimbana maboko !"},
	{"Merveille", "Yaya Patrick... nazali kobanga."},
	{"Patrick", "Nazali awa. Moto moko te akosimba bino."},
	{"Mwana mboka", "Bazali kozonga ! Bazali ebele !"},
	{"Patrick", "Bokitisa mitu ! Nasimbi ekuke !"},
	/* Mission 3 */
	{0, "Misio 3 : Char mpe ndako"},
	{0, "Bika liboso ya char : bombama sima ya eloko"},
	{0, "Masasi ekotobola ebende na yango te"},
	{"Patrick", "Char... Bamemi char mpo na kobundisa mboka moko !"},
	{"Patrick", "Te ! Ndako ya Papa Kasereka te ! Bato bazali na kati !"},
	{0, "Ndako ekweyi na kati ya molinga."},
	{"Mama moko", "Mwana na ngai ! Mwana na ngai azali wapi ?!"},
	{"Tata moko", "Bosalisa ngai ! Mwasi na ngai atikali na kati !"},
	{"Mwana moko", "Mama ! Mama, yanola ngai !"},
	{0, "Kanio ya char ebaluki epai ya Patrick."},
	{"Soda FARDC", "Roquette ! Beta !"},
	{"Sergent Makwala", "FARDC ! Yo, civil ! Ozali naino na bomoi ?"},
	/* Mission 4 */
	{0, "Misio 4 : Koboya kotika bato"},
	{0, "Batela bato bazali kokima elongo na FARDC"},
	{0, "Tikala makasi tii bakamio bakoya"},
	{"Sergent Makwala", "Tokoki lisusu kotelema te. Bato nyonso, bozonga sima !"},
	{"Patrick", "Nakokende te ! Botala bato oyo !"},
	{"Patrick", "Bolingi natika bango awa ?"},
	{"Sergent Makwala", "Patrick, soki totikali, moto moko te akobima na bomoi !"},
	{"Patrick", "Bongo bokende ! Ngai, natikali elongo na bango !"},
	{"Joel", "Sergent, akoyoka biso te..."},
	{"Sergent Makwala", "Limbisa ngai, ndeko na ngai."},
	{0, "Mbeta moko ya crosse. Nyonso ekomi molili."},
	{"Sergent Makwala", "Bozwa bana ! Bana mike liboso !"},
	{"Joel", "Merveille, Junior, Grâce... bomata, noki !"},
	/* Mission 5 */
	{0, "Misio 5 : Kolamuka"},
	{"Patrick", "Nazali wapi ? Nini esalemi ?"},
	{"Joel", "Ozali elongo na biso. Tosengelaki kotika esika na biso."},
	{"Patrick", "Bato ya mboka ? Bana ?"},
	{"Joel", "Bana bazali elongo na biso. Merveille alali pembeni na yo."},
	{"Joel", "Pema. Ozoki."},
	{"Patrick", "Mpe basusu ?"},
	{0, "Joel akitisi miso. Ayanoli te."},
	{"Kalume", "Bamoto ! Sima na biso ! M23 !"},
	{"Sergent Makwala", "Patrick, oyebi kobeta masasi. Zwa fusil oyo !"},
	/* Mission 6 */
	{0, "Misio 6 : Kokima oyo esilaka te"},
	{0, "Kweisa bamoto ya M23 oyo bazali kolanda bakamio"},
	{0, "Kamio ezoki : batela bana"},
	{0, "Kima na makolo tii na zamba"},
	{"Junior", "Patrick ! Bazali ebele koleka !"},
	{"Shofele", "Moteur ! Ezoki, tokoki lisusu kotambola te !"},
	{"Kalume", "Lokolo na ngai... Nakoki lisusu kopota mbangu te. Bokende."},
	{"Patrick", "Tokomema yo ! Totikala elongo !"},
	{"Kalume", "Mama azali kozela ngai na ndako."},
	{"Kalume", "Akanisi ete nakozonga na makolo na ngai mibale."},
	{"Kalume", "Bolakela ngai elaka : botika te kombo na ngai ebunga."},
	{"Kalume", "Kombo na ngai Kalume ! Boyebisa mama na ngai !"},
	{"Sergent Makwala", "Kalume... Bato nyonso, na zamba !"},
	/* Mission 7 */
	{0, "Misio 7 : Mibali oyo batikalaka"},
	{0, "Katisa ebale elongo na bana"},
	{0, "Kende liboso na zamba elongo na basoda"},
	{0, "Koma na ngomba ya bosangani"},
	{"Bahati", "Bokatisa ebale ! Nakosimba bango awa na libongo !"},
	{"Patrick", "Bahati, yaka elongo na biso !"},
	{"Bahati", "Nkolo azali mobateli na ngai... nakozanga eloko te."},
	{"Bahati", "Boyebisa pasteur ete, mbala oyo, natikali tii na suka."},
	{"Bahati", "Bokende ! Botala sima te !"},
	{0, "Na libongo, mongongo ya Bahati ezali naino koyemba. Sima, nye."},
	{"Tshibangu", "Bazingi biso. Tosengeli kobenda bango esika mosusu."},
	{"Tshibangu", "Namoni mabota ebele bazali kokima."},
	{"Tshibangu", "Lelo, nalingi ata kobikisa baye bazali sima na biso."},
	{"Patrick", "Tshibangu, te ! Yo mpe te !"},
	{"Tshibangu", "Nazwi radio. Bakolanda makelele. Bopota mbangu !"},
	{0, "Mosika, radio ezali kosala makelele. Masasi ezali kokende mosika."},
	{"Mwamba", "Patrick. Tala bana oyo bazali sima na biso."},
	{"Mwamba", "Bayebi ata te mpo na nini bazali komona pasi oyo nyonso."},
	{"Mwamba", "Bokende... bokende ! Botika te bakola na makanisi"},
	{"Mwamba", "ete moto moko te abundaki mpo na bango."},
	{"Mwamba", "Mibu na bango ezali mibu ya bitumba te."},
	{"Mwamba", "Ezali mibu ya kozala na bomoi, koseka, koyekola mpe kolota."},
	{"Mwamba", "Soki nazongi te, boyebisa mwasi na ngai ete nalingaka ye."},
	{"Mwamba", "Boyebisa bana na ngai mitano ete tata abundaki mpo na kimia."},
	{"Patrick", "Te ! Tokende elongo !"},
	{"Mwamba", "Mbala oyo, ndeko... tika ngai napesa bango libaku ya kobika."},
	/* Mission 8 */
	{0, "Misio 8 : Esika ya bosangani"},
	{0, "Koma na esika ya bosangani ya FARDC"},
	{"Sergent Makwala", "Tokomi. Tozali na bomoi."},
	{"Patrick", "Kalume... Bahati... Tshibangu... Mwamba..."},
	{"Joel", "Bakozonga lisusu te, Patrick."},
	{"Grâce", "Yaya, basoda bakei wapi ?"},
	{"Patrick", "Batikalaki mpo ete okoka kokola."},
	{"Merveille", "Okoteya ngai lisusu kotanga ?"},
	{"Patrick", "Iyo. Nalakeli yo yango."},
	{"Sergent Makwala", "Armée ezali na posa ya mibali lokola yo, Patrick. Kanisa yango."},
	{0, "Kalume mibu 19. Bahati mibu 34. Tshibangu mibu 46. Mwamba mibu 38."},
	{0, "Bazongaki lisusu te."},
	{0, "Mibu na bango ezali mibu ya bitumba te."},
	{0, "Ezali mibu ya kozala na bomoi, koseka, koyekola mpe kolota."},
	{0, "SUKA YA ETENI YA LIBOSO - KIVUNDA, 2012"},
};
#endif
