// Keep address lookups local. The lists suggest common places, with manual entry for others.
(() => {
  const names=new Intl.DisplayNames('en',{type:'region'});
  const countries='AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW'.split(' ').map(c=>names.of(c)).sort();
  const places={
    Malaysia:{
      'Kuala Lumpur':'Kuala Lumpur|Setapak|Wangsa Maju|Kepong|Cheras|Bangsar|Sentul|Segambut|Bukit Bintang|Bukit Jalil|Brickfields|Mont Kiara|Sri Petaling|Titiwangsa|Ampang Hilir|Sri Hartamas|Seputeh|Lembah Pantai|Desa ParkCity|Jinjang|Pantai Dalam|Salak Selatan|Sungai Besi|Taman Tun Dr Ismail',
      Selangor:'Shah Alam|Petaling Jaya|Subang Jaya|Klang|Puchong|Kajang|Bangi|Ampang|Cheras|Gombak|Batu Caves|Selayang|Rawang|Cyberjaya|Seri Kembangan|Semenyih|Sepang|Dengkil|Kuala Selangor|Banting|Balakong|Kota Damansara|Kuala Kubu Bharu|Kapar|Sungai Buloh|Sungai Besar|Sabak Bernam|Tanjong Karang|Hulu Langat',
      Johor:'Johor Bahru|Iskandar Puteri|Batu Pahat|Kluang|Kota Tinggi|Kulai|Mersing|Muar|Pasir Gudang|Pontian|Segamat|Tangkak|Skudai|Senai|Ulu Tiram|Yong Peng',
      Kedah:'Alor Setar|Sungai Petani|Kulim|Jitra|Kuah|Langkawi|Baling|Gurun|Pendang|Yan|Kuala Kedah|Changlun',
      Kelantan:'Kota Bharu|Bachok|Gua Musang|Jeli|Kuala Krai|Machang|Pasir Mas|Pasir Puteh|Tanah Merah|Tumpat',
      Labuan:'Labuan|Victoria',
      Melaka:'Melaka City|Ayer Keroh|Alor Gajah|Jasin|Masjid Tanah|Batu Berendam|Klebang|Merlimau',
      'Negeri Sembilan':'Seremban|Nilai|Port Dickson|Bahau|Tampin|Rembau|Kuala Pilah|Jelebu|Gemas',
      Pahang:'Kuantan|Temerloh|Bentong|Raub|Pekan|Jerantut|Kuala Lipis|Mentakab|Tanah Rata|Cameron Highlands|Rompin|Maran',
      Penang:'George Town|Butterworth|Bayan Lepas|Bukit Mertajam|Gelugor|Perai|Balik Pulau|Nibong Tebal|Tanjung Bungah|Simpang Ampat|Kepala Batas',
      Perak:'Ipoh|Taiping|Teluk Intan|Lumut|Manjung|Batu Gajah|Sitiawan|Kampar|Kuala Kangsar|Tanjung Malim|Tapah|Gerik|Parit Buntar|Seri Iskandar',
      Perlis:'Kangar|Arau|Kuala Perlis|Padang Besar|Simpang Empat',
      Putrajaya:'Putrajaya',
      Sabah:'Kota Kinabalu|Sandakan|Tawau|Lahad Datu|Keningau|Semporna|Kudat|Penampang|Papar|Tuaran|Ranau|Beaufort|Kota Belud|Putatan',
      Sarawak:'Kuching|Miri|Sibu|Bintulu|Samarahan|Kota Samarahan|Sri Aman|Sarikei|Limbang|Mukah|Betong|Kapit|Serian|Bau|Saratok',
      Terengganu:'Kuala Terengganu|Kuala Nerus|Kemaman|Dungun|Marang|Besut|Setiu|Hulu Terengganu|Chukai|Jerteh'
    },
    Singapore:{'Central Region':'Singapore|Bishan|Toa Payoh','North Region':'Woodlands|Yishun','East Region':'Tampines|Bedok','North-East Region':'Sengkang|Hougang','West Region':'Jurong East|Clementi'},
    Indonesia:{'DKI Jakarta':'Jakarta','West Java':'Bandung|Bekasi|Depok','East Java':'Surabaya|Malang',Bali:'Denpasar','North Sumatra':'Medan'},
    India:{'Tamil Nadu':'Chennai|Coimbatore|Madurai|Tiruchirappalli',Karnataka:'Bengaluru|Mysuru',Kerala:'Kochi|Thiruvananthapuram',Maharashtra:'Mumbai|Pune',Delhi:'New Delhi|Delhi',Telangana:'Hyderabad'},
    Thailand:{Bangkok:'Bangkok',Songkhla:'Hat Yai|Songkhla',Phuket:'Phuket'},
    Brunei:{'Brunei-Muara':'Bandar Seri Begawan',Belait:'Kuala Belait|Seria',Tutong:'Tutong',Temburong:'Bangar'}
  };
  const regions=Object.keys(places.Malaysia).sort();
  const cities=(country,state)=>String(typeof places[country]?.[state]==='string'?places[country][state]:'').split('|').filter(Boolean).sort();
  const territories=[...new Set(['Klang Valley',...regions,...regions.flatMap(s=>cities('Malaysia',s))])];
  const languages='Bahasa Malaysia|English|Mandarin|Tamil|Cantonese|Hokkien|Hakka|Malayalam|Hindi|Telugu|Iban|Kadazan|Dusun|Bidayuh|Teochew|Foochow|Punjabi|Urdu|Bengali|Indonesian|Thai|Vietnamese|Japanese|Korean|Arabic|Spanish|French|German|Tagalog|Malaysian Sign Language'.split('|');
  window.applicationChoices={countries,places,regions,cities,territories,languages};
})();
