"""Hindi spellings of common Indian first names, surnames and titles.

A language model gets many of these wrong, mostly by a short or long vowel, and the voice then
says the name wrongly. The list was written by hand for this project (no copied data set) and
holds general names only, never anybody from a sheet. Add a missing name here with every usual
English spelling: ``Hindi=english,english``.
"""

from __future__ import annotations

_FIRST_NAMES = """
आकाश=akash,aakash आलोक=alok,aalok आनंद=anand आरती=aarti,arti आरव=aarav आर्या=aarya
आर्यन=aryan,aaryan आशा=asha आशीष=ashish,aashish आशुतोष=ashutosh आयुष=ayush,aayush
आदित्य=aditya,aaditya आदर्श=adarsh आदिल=adil आमिर=aamir आयशा=ayesha,aisha आसिफ=asif
आफताब=aftab अभिषेक=abhishek अभिनव=abhinav अभय=abhay अजय=ajay अजीत=ajit,ajeet अखिल=akhil
अखिलेश=akhilesh अक्षय=akshay अली=ali अमन=aman अमर=amar अमित=amit अमृता=amrita अमोल=amol
अनामिका=anamika अनन्या=ananya अनिल=anil अनीता=anita,aneeta अंजलि=anjali अंजू=anju
अंकित=ankit अंकिता=ankita अंकुर=ankur अनूप=anup,anoop अनुज=anuj अनुपम=anupam
अनुराधा=anuradha अनुराग=anurag अनुष्का=anushka अपर्णा=aparna अपूर्वा=apoorva,apurva
अर्चना=archana अर्जुन=arjun अरुण=arun अरुणा=aruna अरविंद=arvind,arbind अशोक=ashok
अश्विनी=ashwini,ashwani अतुल=atul अवधेश=awadhesh,avadhesh अविनाश=avinash अब्दुल=abdul
अहमद=ahmad,ahmed अनवर=anwar अर्पित=arpit इमरान=imran इंदिरा=indira इंदु=indu
ईशा=isha,esha ईशान=ishan उमा=uma उमेश=umesh उपेंद्र=upendra उर्मिला=urmila उषा=usha
एकता=ekta ऐश्वर्या=aishwarya ओम=om ओमप्रकाश=omprakash ऋषि=rishi ऋतिक=hrithik,ritik
ऋतु=ritu कबीर=kabir,kabeer कैलाश=kailash काजल=kajal कल्पना=kalpana कमल=kamal
कमला=kamla,kamala कमलेश=kamlesh कंचन=kanchan कपिल=kapil करण=karan करिश्मा=karishma
कार्तिक=kartik,karthik कविता=kavita,kavitha काव्या=kavya किरण=kiran किशन=kishan,kishen
किशोर=kishore,kishor कोमल=komal कृष्णा=krishna कृतिका=kritika कुलदीप=kuldeep कुमुद=kumud
कुणाल=kunal कुसुम=kusum खुशबू=khushboo खुशी=khushi गगन=gagan गणेश=ganesh गौरव=gaurav
गौरी=gauri गौतम=gautam गायत्री=gayatri गीता=geeta,gita गीतांजलि=geetanjali,gitanjali
गिरीश=girish गोपाल=gopal गोविंद=govind गुरप्रीत=gurpreet गुरमीत=gurmeet चंदन=chandan
चंद्र=chandra चेतन=chetan चेतना=chetna जगदीश=jagdish जसप्रीत=jaspreet जसविंदर=jaswinder
जतिन=jatin जया=jaya जयेश=jayesh जितेंद्र=jitendra जीतेश=jitesh ज्योति=jyoti जावेद=javed
ज़ैनब=zainab तरुण=tarun तनु=tanu तनुजा=tanuja तन्वी=tanvi तारा=tara तेजस=tejas
तुषार=tushar दीपक=deepak,dipak दीपा=deepa,dipa दीपिका=deepika,dipika दीप्ति=deepti,dipti
देव=dev देवेंद्र=devendra,devender धनंजय=dhananjay धर्मेंद्र=dharmendra
धीरज=dheeraj,dhiraj ध्रुव=dhruv दिलीप=dilip,deelip दिनेश=dinesh दिव्या=divya
दुर्गा=durga नरेंद्र=narendra,narender नरेश=naresh नवीन=naveen,navin नवनीत=navneet
नेहा=neha नीलम=neelam,nilam नीरज=neeraj,niraj नीतू=neetu,nitu निखिल=nikhil निशा=nisha
निशांत=nishant नितिन=nitin,nithin नितेश=nitesh नीतीश=nitish निधि=nidhi निर्मला=nirmala
नसीम=naseem पल्लवी=pallavi पंकज=pankaj पारुल=parul पवन=pavan,pawan पायल=payal
पीयूष=piyush,peeyush पूजा=pooja,puja पूनम=poonam,punam प्रदीप=pradeep,pradip
प्रकाश=prakash प्रमोद=pramod प्रणव=pranav प्रशांत=prashant,prasanth
प्रतीक=prateek,pratik प्रतिभा=pratibha प्रवीण=praveen,pravin प्रेम=prem
प्रीति=preeti,priti प्रिया=priya प्रियंका=priyanka पुनीत=puneet,punit पुष्पा=pushpa
फरहान=farhan फातिमा=fatima बबीता=babita बलराम=balram भारत=bharat भारती=bharti,bharati
भावना=bhavna,bhawna भूपेंद्र=bhupendra भूपिंदर=bhupinder मधु=madhu मधुर=madhur
महेंद्र=mahendra,mahender महेश=mahesh ममता=mamta,mamata मंजीत=manjeet,manjit मंजू=manju
मनीष=manish,maneesh मनीषा=manisha,maneesha मनोज=manoj मनोहर=manohar मानसी=mansi
मीना=meena,mina मीनाक्षी=meenakshi,minakshi मीरा=meera,mira मोहन=mohan मोहित=mohit
मोनिका=monika,monica मुकेश=mukesh मुकुल=mukul मुरली=murali,murli
मोहम्मद=mohammad,mohammed,muhammad नंदिनी=nandini यश=yash यशवंत=yashwant
योगेंद्र=yogendra योगेश=yogesh युवराज=yuvraj रचना=rachna,rachana राधा=radha
राधिका=radhika राघव=raghav राहुल=rahul,raahul राज=raj राजा=raja राजीव=rajeev,rajiv
राजेंद्र=rajendra,rajender,rajinder राजेश=rajesh राजकुमार=rajkumar राजू=raju
राकेश=rakesh राम=ram रमेश=ramesh रंजीत=ranjeet,ranjit रणवीर=ranveer रश्मि=rashmi
रवि=ravi रवींद्र=ravindra,ravinder रेखा=rekha रेणु=renu रिया=riya,ria रितेश=ritesh
रीता=reeta,rita रोहन=rohan रोहित=rohit रूपा=rupa,roopa रूपेश=rupesh रुबीना=rubina
रुचि=ruchi सागर=sagar साहिल=sahil सचिन=sachin समीर=sameer,samir संदीप=sandeep,sandip
संगीता=sangeeta,sangita संजय=sanjay संजीव=sanjeev,sanjiv संजना=sanjana संतोष=santosh
सपना=sapna सरिता=sarita सरोज=saroj सतीश=satish सत्यम=satyam सौरभ=saurabh,sourabh
सविता=savita सीमा=seema,sima शबनम=shabnam शैलेश=shailesh शक्ति=shakti शालिनी=shalini
शंकर=shankar शांति=shanti शरद=sharad शशि=shashi शेखर=shekhar शिखा=shikha शिल्पा=shilpa
शिव=shiv शिवम=shivam शिवानी=shivani श्रद्धा=shraddha श्रेया=shreya श्वेता=shweta
शुभम=shubham श्याम=shyam शाहरुख=shahrukh शबाना=shabana सलमान=salman सना=sana
सिद्धार्थ=siddharth,sidharth सिमरन=simran स्मिता=smita स्नेहा=sneha सोनाली=sonali
सोनिया=sonia,soniya सोनू=sonu सुधा=sudha सुधीर=sudhir,sudheer सुजाता=sujata सुमन=suman
सुमित=sumit सुनील=sunil,suneel सुनीता=sunita,suneeta सुरभि=surbhi सुरेंद्र=surendra
सुरेंदर=surender सुरेश=suresh सुषमा=sushma सुशील=sushil,susheel सुशीला=sushila,susheela
स्वाति=swati तान्या=tanya त्रिलोक=trilok वंदना=vandana वर्षा=varsha वरुण=varun
विद्या=vidya विजय=vijay विकास=vikas विक्रम=vikram विक्रांत=vikrant विमल=vimal
विमला=vimla विनय=vinay विनीता=vinita,vineeta विनीत=vineet,vinit विनोद=vinod विपिन=vipin
विराट=virat वीरेंद्र=virendra,virender विशाल=vishal विष्णु=vishnu विवेक=vivek
हरप्रीत=harpreet हरि=hari हरीश=harish हर्ष=harsh हर्षित=harshit हेमंत=hemant हेमा=hema
हिमांशु=himanshu हितेश=hitesh हिना=hina,heena लक्ष्मी=lakshmi,laxmi लता=lata
लक्ष्मण=lakshman,laxman ललित=lalit ललिता=lalita लोकेश=lokesh सतबीर=satbir
सतवीर=satveer,satvir सतपाल=satpal सत्यपाल=satyapal सत्यवान=satyawan,satyavan
रणबीर=ranbir बलवान=balwan बलबीर=balbir बलविंदर=balwinder लखविंदर=lakhwinder
कुलविंदर=kulwinder परमजीत=paramjit,paramjeet अमरजीत=amarjeet,amarjit सुखविंदर=sukhwinder
सुखदेव=sukhdev तेजपाल=tejpal तेजिंदर=tejinder धर्मपाल=dharampal,dharmpal रामपाल=rampal
राजपाल=rajpal महिपाल=mahipal यशपाल=yashpal ओमपाल=ompal ओमवती=omvati,omwati
महावीर=mahavir,mahaveer जयप्रकाश=jaiprakash,jayprakash रामकुमार=ramkumar
रामनिवास=ramniwas रामेश्वर=rameshwar कृष्ण=krishan जगबीर=jagbir जगमोहन=jagmohan
सोमबीर=sombir प्रताप=pratap भगवान=bhagwan भीम=bhim सुमित्रा=sumitra सावित्री=savitri
बिमला=bimla राजबाला=rajbala शकुंतला=shakuntala दर्शना=darshana रोशनी=roshni रोशन=roshan
ज्योत्स्ना=jyotsna अंकुश=ankush मयंक=mayank हार्दिक=hardik ऋषभ=rishabh,rishab
शिवांगी=shivangi श्रुति=shruti सृष्टि=srishti इशिता=ishita अदिति=aditi अनिकेत=aniket
अंशुल=anshul अंशु=anshu प्रांजल=pranjal पलक=palak मुस्कान=muskan विहान=vihaan,vihan
रुद्र=rudra अर्णव=arnav देवांश=devansh अथर्व=atharv कृष=krish सुहानी=suhani वैभव=vaibhav
वैशाली=vaishali विभा=vibha बृजेश=brijesh बृजमोहन=brijmohan
चंद्रशेखर=chandrashekhar,chandrasekhar चंद्रकांत=chandrakant दयानंद=dayanand
हनुमान=hanuman इंद्रजीत=inderjeet,inderjit,indrajit नंदकिशोर=nandkishore,nandkishor
सूरज=suraj सूर्या=surya उदय=uday
"""

_SURNAMES = """
अग्रवाल=agarwal,aggarwal,agrawal अहलावत=ahlawat अहूजा=ahuja अंसारी=ansari अरोड़ा=arora
अवस्थी=awasthi अय्यर=iyer,aiyar आचार्य=acharya आहूजा=aahuja इकबाल=iqbal
उपाध्याय=upadhyay,upadhyaya कपूर=kapoor,kapur कौर=kaur कौशिक=kaushik कश्यप=kashyap
खान=khan खन्ना=khanna खुराना=khurana कुलकर्णी=kulkarni कुमार=kumar,kumaar कुमारी=kumari
कुशवाहा=kushwaha कोहली=kohli गर्ग=garg गहलोत=gehlot गिल=gill गोस्वामी=goswami
गोयल=goyal,goel गुप्ता=gupta गुर्जर=gurjar घोष=ghosh चक्रवर्ती=chakraborty,chakravarty
चंद=chand चतुर्वेदी=chaturvedi चटर्जी=chatterjee चौबे=chaubey,choubey
चौधरी=chaudhary,choudhary,chaudhari,chowdhury चौहान=chauhan,chouhan चव्हाण=chavan
चोपड़ा=chopra छाबड़ा=chhabra जाधव=jadhav जैन=jain जायसवाल=jaiswal,jayaswal जाट=jat
जोशी=joshi झा=jha टंडन=tandon ठाकुर=thakur ठाकरे=thackeray डोगरा=dogra तंवर=tanwar
त्रिपाठी=tripathi त्यागी=tyagi तिवारी=tiwari,tewari दास=das दत्त=dutt दत्ता=dutta,datta
दहिया=dahiya देसाई=desai देशमुख=deshmukh देशपांडे=deshpande देवी=devi
दीक्षित=dixit,dikshit दुबे=dubey,dube द्विवेदी=dwivedi धवन=dhawan नागर=nagar
नायर=nair,nayar नायक=nayak,naik नेगी=negi पाल=pal पांडे=pande पांडेय=pandey,pandeya
पटेल=patel पाटिल=patil पाठक=pathak पंत=pant पवार=pawar प्रसाद=prasad प्रजापति=prajapati
पुरोहित=purohit फोगाट=phogat बजाज=bajaj बनर्जी=banerjee बंसल=bansal बत्रा=batra
बेगम=begum बिष्ट=bisht बोस=bose भारद्वाज=bharadwaj,bhardwaj भाटिया=bhatia भट्ट=bhatt
भट्टाचार्य=bhattacharya भंडारी=bhandari मल्होत्रा=malhotra मलिक=malik मौर्य=maurya
मेहरा=mehra मेहता=mehta मिश्रा=mishra,misra मित्तल=mittal मोदी=modi मुखर्जी=mukherjee
नागपाल=nagpal यादव=yadav राणा=rana रानी=rani राठौर=rathore राठौड़=rathod राठी=rathi रावत=rawat
रस्तोगी=rastogi राव=rao राय=rai रेड्डी=reddy लाल=lal वर्मा=verma,varma
वशिष्ठ=vashisth,vashishth व्यास=vyas शाह=shah शर्मा=sharma शेख=sheikh,shaikh
शेखावत=shekhawat शिंदे=shinde शुक्ला=shukla श्रीवास्तव=srivastava,shrivastava,srivastav
सिंह=singh सिंधिया=scindia सक्सेना=saxena,saksena सैनी=saini सेन=sen सेठी=sethi सेठ=seth
सिन्हा=sinha सोलंकी=solanki सोनी=soni सूद=sood सूरी=suri हुड्डा=hooda
हुसैन=hussain,husain छिकारा=chhikara,chikara सांगवान=sangwan खरब=kharb
भदौरिया=bhadoria,bhadauria,bhadouria केजरीवाल=kejriwal बराड़=brar ढिल्लों=dhillon
सिद्धू=sidhu,siddhu संधू=sandhu ग्रेवाल=grewal बाजवा=bajwa चीमा=cheema मान=mann,maan
दलाल=dalal देशवाल=deswal,deshwal नैन=nain पूनिया=punia,poonia श्योराण=sheoran
सहरावत=sehrawat,sherawat ढुल=dhull गुलिया=gulia जाखड़=jakhar बेनीवाल=beniwal
गोदारा=godara बिश्नोई=bishnoi चहल=chahal ढांडा=dhanda नांदल=nandal सिहाग=sihag
तोमर=tomar परमार=parmar भाटी=bhati चंदेल=chandel सिसोदिया=sisodia राजपूत=rajput
निषाद=nishad पासवान=paswan मांझी=manjhi महतो=mahto मंडल=mandal लोधी=lodhi सोनकर=sonkar
वाल्मीकि=valmiki जांगड़ा=jangra रोहिल्ला=rohilla पांचाल=panchal कंबोज=kamboj
गुज्जर=gujjar मेघवाल=meghwal अधिकारी=adhikari रावल=rawal ओझा=ojha पांड्या=pandya
पारीक=pareek मेनन=menon पिल्लई=pillai नायडू=naidu गौड़ा=gowda शेट्टी=shetty
कांबले=kamble गायकवाड़=gaikwad सावंत=sawant भोसले=bhosale,bhosle
"""

_TITLES = """
डॉक्टर=dr श्री=shri,sri,shree श्रीमती=smt,shrimati सुश्री=sushri मिस्टर=mr मिसेज=mrs
मिस=ms,miss प्रोफेसर=prof,professor पंडित=pt,pandit एडवोकेट=adv,advocate मोहम्मद=md,mohd
कुमार=kr
"""

_LETTERS = """
a=ए b=बी c=सी d=डी e=ई f=एफ g=जी h=एच i=आई j=जे k=के l=एल m=एम n=एन o=ओ p=पी q=क्यू r=आर
s=एस t=टी u=यू v=वी w=डब्ल्यू x=एक्स y=वाई z=ज़ेड
"""


def _table(*blocks: str) -> dict[str, str]:
    table: dict[str, str] = {}
    for entry in " ".join(blocks).split():
        hindi, _, romans = entry.partition("=")
        for roman in romans.split(","):
            table[roman] = hindi
    return table


COMMON_NAMES: dict[str, str] = _table(_TITLES, _SURNAMES, _FIRST_NAMES)
# How a single English letter is read aloud, for initials such as "S. K.".
LETTER_NAMES: dict[str, str] = dict(pair.split("=") for pair in _LETTERS.split())
