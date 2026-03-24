#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RMAC Weather Dashboard 2.8.3 (Expanded City Selection)
- Legend ~20% larger.
- Layout: tighter left/right margins, "Date" x-label, slightly lower bottom.
- Inline top labels: severity-only for Rain/Snow; "Fog" for fog (no % text).
- Dynamic shading: alpha = (daily chance / 100) * 0.95+0.05 (a bit darker).
- Zip-only UI (removed City/State and Use My Location).
"""
import os, sys, math, colorsys, json
import tkinter as tk
from tkinter import messagebox
import tkinter.font as tkFont
import requests
from urllib.parse import quote
from datetime import datetime, timezone, timedelta
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.dates as mdates
import matplotlib.font_manager as fm
import matplotlib as mpl

# ---- Style constants ----
mpl.rcParams['hatch.linewidth'] = 0.35

ALPHA_BACKPLATE = 0.256
LW_TEMP = 2.0; LW_WIND = 1.1; LW_HUMI = 0.9; LW_DEW = 0.6; LW_TIDE = 1.1; LW_PRESS = 0.2

RAIN_FACE_RGBA = (0.96, 0.96, 0.96, 0.089)
RAIN_EDGE_RGBA = (0.45, 0.45, 0.45, 0.38)
RAIN_HATCH     = '/'
SNOW_FACE_RGBA = (0.96, 0.96, 0.96, 0.072)
SNOW_EDGE_RGBA = (0.45, 0.45, 0.45, 0.308)
SNOW_HATCH     = '-'
FOG_FACE_RGBA  = (0.94, 0.94, 0.94, 0.088)

MOON_STRIP_Y   = 1.06
ICON_ABS_PAD_F  = 2.4
ICON_FRAC_PAD   = 0.02
LABEL_ABS_PAD_F = 0.2
INLINE_Y = 0.985

COL_TEMP = '#d62728'
COL_WIND = '#2ca02c'
COL_HUMI = '#1f77b4'
COL_DEW  = '#ff7f0e'
COL_TIDE = '#f2c200'
COL_TEMP = '#d62728'
COL_WIND = '#2ca02c'
COL_HUMI = '#1f77b4'
COL_DEW  = '#ff7f0e'
COL_TIDE = '#f2c200'
COL_PRESS= '#9467bd'

# ---- Major cities by state (5-50 cities per state with geographic diversity) ----
MAJOR_CITIES = {
    'AL': [('Birmingham', '35201'), ('Huntsville', '35801'), ('Mobile', '36601'), ('Montgomery', '36101'), ('Tuscaloosa', '35401'), ('Gadsden', '35901'), ('Dothan', '36301'), ('Auburn', '36830'), ('Anniston', '36201'), ('Florence', '35630')],
    'AK': [('Anchorage', '99501'), ('Fairbanks', '99701'), ('Juneau', '99801'), ('Sitka', '99835'), ('Ketchikan', '99901'), ('Palmer', '99645'), ('Wasilla', '99654')],
    'AZ': [('Phoenix', '85001'), ('Tucson', '85701'), ('Mesa', '85201'), ('Chandler', '85224'), ('Glendale', '85301'), ('Scottsdale', '85251'), ('Gilbert', '85234'), ('Tempe', '85281'), ('Peoria', '85345'), ('Surprise', '85374'), ('Yuma', '85364'), ('Flagstaff', '86001'), ('Lake Havasu City', '86403'), ('Bullhead City', '86442'), ('Prescott', '86301')],
    'AR': [('Little Rock', '72201'), ('Fayetteville', '72701'), ('Fort Smith', '72901'), ('Springdale', '72762'), ('Jonesboro', '72401'), ('North Little Rock', '72114'), ('Pine Bluff', '71601'), ('Texarkana', '75501'), ('Hot Springs', '71901'), ('Conway', '72032')],
    'CA': [('Los Angeles', '90001'), ('San Diego', '92101'), ('San Jose', '95101'), ('San Francisco', '94101'), ('Fresno', '93701'), ('Sacramento', '95814'), ('Long Beach', '90801'), ('Oakland', '94601'), ('Bakersfield', '93301'), ('Anaheim', '92801'), ('Santa Ana', '92701'), ('Irvine', '92602'), ('Riverside', '92501'), ('Stockton', '95202'), ('Chula Vista', '91910'), ('Fremont', '94536'), ('San Bernardino', '92401'), ('Modesto', '95350'), ('Oxnard', '93030'), ('Fontana', '92335'), ('Moreno Valley', '92553'), ('Huntington Beach', '92646'), ('Santa Clarita', '91350'), ('Garden Grove', '92840'), ('Oceanside', '92054'), ('Rancho Cucamonga', '91730'), ('Visalia', '93277'), ('Santa Rosa', '95401'), ('Salinas', '93901'), ('Vallejo', '94590'), ('Antioch', '94509'), ('Vacaville', '95688'), ('Reno', '89501'), ('Eureka', '95501'), ('Red Bluff', '96080')],
    'CO': [('Denver', '80201'), ('Colorado Springs', '80901'), ('Aurora', '80010'), ('Fort Collins', '80521'), ('Lakewood', '80214'), ('Thornton', '80229'), ('Pueblo', '81001'), ('Arvada', '80001'), ('Westminster', '80030'), ('Centennial', '80111'), ('Greeley', '80631'), ('Grand Junction', '81501'), ('Longmont', '80501'), ('Boulder', '80301'), ('Loveland', '80537')],
    'CT': [('Bridgeport', '06601'), ('New Haven', '06501'), ('Hartford', '06101'), ('Stamford', '06901'), ('Waterbury', '06701'), ('Norwalk', '06850'), ('Danbury', '06810'), ('New Britain', '06050'), ('West Hartford', '06107'), ('Greenwich', '06830'), ('Meriden', '06450'), ('Milford', '06460'), ('Wallingford', '06492')],
    'DE': [('Wilmington', '19801'), ('Dover', '19901'), ('Newark', '19702'), ('Middletown', '19709'), ('Smyrna', '19977'), ('Milford', '19963')],
    'FL': [('Jacksonville', '32099'), ('Miami', '33101'), ('Tampa', '33601'), ('Orlando', '32801'), ('St. Petersburg', '33701'), ('Hialeah', '33010'), ('Tallahassee', '32301'), ('Fort Lauderdale', '33301'), ('Cape Coral', '33904'), ('Pembroke Pines', '33025'), ('Hollywood', '33019'), ('Gainesville', '32601'), ('Coral Springs', '33071'), ('Clearwater', '33755'), ('Miami Gardens', '33169'), ('Palm Bay', '32907'), ('Pompano Beach', '33060'), ('West Palm Beach', '33401'), ('Lakeland', '33801'), ('Davie', '33314'), ('Boca Raton', '33427'), ('Sunrise', '33351'), ('Miami Beach', '33139'), ('Deltona', '32725'), ('Largo', '33770'), ('Deerfield Beach', '33441'), ('Boynton Beach', '33426'), ('Melbourne', '32901'), ('Kissimmee', '34741'), ('Lauderhill', '33313'), ('Naples', '34102'), ('Sarasota', '34236'), ('Ocala', '34470'), ('Fort Myers', '33901'), ('Panama City', '32401'), ('Pensacola', '32501')],
    'GA': [('Atlanta', '30301'), ('Augusta', '30901'), ('Columbus', '31901'), ('Macon', '31201'), ('Savannah', '31401'), ('Athens', '30601'), ('Sandy Springs', '30328'), ('Roswell', '30075'), ('Johns Creek', '30022'), ('Warner Robins', '31088'), ('Alpharetta', '30004'), ('Marietta', '30060'), ('Valdosta', '31601'), ('Dalton', '30720'), ('Gainesville', '30501')],
    'HI': [('Honolulu', '96801'), ('Pearl City', '96782'), ('Kailua', '96734'), ('Kaneohe', '96744'), ('Waipahu', '96797')],
    'ID': [('Boise', '83701'), ('Meridian', '83642'), ('Nampa', '83651'), ('Idaho Falls', '83401'), ('Pocatello', '83201'), ('Caldwell', '83605'), ('Coeur d\'Alene', '83814'), ('Twin Falls', '83301'), ('Lewiston', '83501'), ('Moscow', '83843')],
    'IL': [('Chicago', '60601'), ('Aurora', '60502'), ('Rockford', '61101'), ('Joliet', '60431'), ('Naperville', '60540'), ('Springfield', '62701'), ('Peoria', '61601'), ('Elgin', '60120'), ('Waukegan', '60085'), ('Cicero', '60804'), ('Champaign', '61820'), ('Bloomington', '61701'), ('Evanston', '60201'), ('Palatine', '60067'), ('Decatur', '62523')],
    'IN': [('Indianapolis', '46201'), ('Fort Wayne', '46801'), ('Evansville', '47701'), ('South Bend', '46601'), ('Carmel', '46032'), ('Bloomington', '47401'), ('Hammond', '46320'), ('Gary', '46401'), ('Lafayette', '47901'), ('Muncie', '47302'), ('Terre Haute', '47801'), ('Anderson', '46011'), ('Kokomo', '46901'), ('Valparaiso', '46383')],
    'IA': [('Des Moines', '50301'), ('Cedar Rapids', '52401'), ('Davenport', '52801'), ('Sioux City', '51101'), ('Waterloo', '50701'), ('Iowa City', '52240'), ('Council Bluffs', '51501'), ('Ames', '50010'), ('West Des Moines', '50265'), ('Ankeny', '50021'), ('Urbandale', '50322'), ('Cedar Falls', '50613'), ('Dubuque', '52001'), ('Marshalltown', '50158')],
    'KS': [('Wichita', '67201'), ('Overland Park', '66204'), ('Kansas City', '66101'), ('Topeka', '66601'), ('Olathe', '66061'), ('Lawrence', '66044'), ('Shawnee', '66216'), ('Manhattan', '66502'), ('Lenexa', '66215'), ('Salina', '67401'), ('Hutchinson', '67501'), ('Leavenworth', '66048'), ('Garden City', '67846'), ('Dodge City', '67801'), ('Scott City', '67871')],
    'KY': [('Louisville', '40201'), ('Lexington', '40502'), ('Bowling Green', '42101'), ('Owensboro', '42301'), ('Covington', '41011'), ('Hopkinsville', '42240'), ('Richmond', '40475'), ('Florence', '41042'), ('Georgetown', '40324'), ('Henderson', '42420'), ('Nicholasville', '40356'), ('Elizabethtown', '42701'), ('Frankfort', '40601'), ('Paducah', '42001')],
    'LA': [('New Orleans', '70112'), ('Baton Rouge', '70801'), ('Shreveport', '71101'), ('Metairie', '70001'), ('Lafayette', '70501'), ('Lake Charles', '70601'), ('Kenner', '70062'), ('Bossier City', '71111'), ('Monroe', '71201'), ('Alexandria', '71301'), ('Houma', '70360'), ('Marrero', '70072'), ('Mandeville', '70448'), ('Thibodaux', '70301')],
    'ME': [('Portland', '04101'), ('Lewiston', '04240'), ('Bangor', '04401'), ('South Portland', '04106'), ('Auburn', '04210'), ('Biddeford', '04005'), ('Augusta', '04330'), ('Saco', '04072'), ('Westbrook', '04092'), ('Windham', '04062'), ('Gorham', '04038'), ('York', '03909'), ('Presque Isle', '04769'), ('Caribou', '04736')],
    'MD': [('Baltimore', '21201'), ('Columbia', '21044'), ('Germantown', '20874'), ('Silver Spring', '20901'), ('Waldorf', '20601'), ('Glen Burnie', '21060'), ('Ellicott City', '21042'), ('Frederick', '21701'), ('Dundalk', '21222'), ('Bethesda', '20814'), ('Bowie', '20715'), ('Towson', '21204'), ('Gaithersburg', '20877'), ('Salisbury', '21801')],
    'MA': [('Boston', '02101'), ('Worcester', '01601'), ('Springfield', '01101'), ('Lowell', '01850'), ('Cambridge', '02138'), ('New Bedford', '02740'), ('Brockton', '02301'), ('Quincy', '02169'), ('Lynn', '01901'), ('Fall River', '02720'), ('Newton', '02458'), ('Somerville', '02143'), ('Lawrence', '01840'), ('Fitchburg', '01420')],
    'MI': [('Detroit', '48201'), ('Grand Rapids', '49501'), ('Warren', '48089'), ('Sterling Heights', '48310'), ('Lansing', '48906'), ('Ann Arbor', '48103'), ('Flint', '48501'), ('Dearborn', '48120'), ('Livonia', '48150'), ('Westland', '48185'), ('Troy', '48083'), ('Farmington Hills', '48331'), ('Kalamazoo', '49001'), ('Saginaw', '48601'), ('Traverse City', '49684')],
    'MN': [('Minneapolis', '55401'), ('Saint Paul', '55101'), ('Rochester', '55901'), ('Duluth', '55801'), ('Bloomington', '55420'), ('Brooklyn Park', '55428'), ('Plymouth', '55441'), ('Saint Cloud', '56301'), ('Eagan', '55120'), ('Woodbury', '55125'), ('Maple Grove', '55311'), ('Coon Rapids', '55433'), ('Mankato', '56001'), ('Moorhead', '56560')],
    'MS': [('Jackson', '39201'), ('Gulfport', '39501'), ('Southaven', '38671'), ('Hattiesburg', '39401'), ('Biloxi', '39530'), ('Meridian', '39301'), ('Tupelo', '38801'), ('Greenville', '38701'), ('Olive Branch', '38654'), ('Horn Lake', '38637'), ('Clarksdale', '38614'), ('Pearl', '39208'), ('Vicksburg', '39180'), ('Greenwood', '38930')],
    'MO': [('Kansas City', '64101'), ('Saint Louis', '63101'), ('Springfield', '65801'), ('Independence', '64050'), ('Columbia', '65201'), ('Lee\'s Summit', '64063'), ('O\'Fallon', '63366'), ('Saint Joseph', '64501'), ('Saint Charles', '63301'), ('Saint Peters', '63376'), ('Blue Springs', '64014'), ('Florissant', '63031'), ('Joplin', '64801'), ('Cape Girardeau', '63701')],
    'MT': [('Billings', '59101'), ('Missoula', '59801'), ('Great Falls', '59401'), ('Bozeman', '59715'), ('Butte', '59701'), ('Helena', '59601'), ('Kalispell', '59901'), ('Havre', '59501'), ('Anaconda', '59711'), ('Miles City', '59301'), ('Belgrade', '59714'), ('Livingston', '59047')],
    'NE': [('Omaha', '68101'), ('Lincoln', '68501'), ('Bellevue', '68005'), ('Grand Island', '68801'), ('Kearney', '68845'), ('Fremont', '68025'), ('Hastings', '68901'), ('North Platte', '69101'), ('Norfolk', '68701'), ('Columbus', '68601'), ('Papillion', '68046'), ('La Vista', '68128'), ('Scottsbluff', '69361')],
    'NV': [('Las Vegas', '89101'), ('Henderson', '89002'), ('Reno', '89501'), ('North Las Vegas', '89030'), ('Sparks', '89431'), ('Carson City', '89701'), ('Fernley', '89408'), ('Mesquite', '89024'), ('Boulder City', '89005'), ('Elko', '89801'), ('Laughlin', '89028'), ('Tonopah', '89049')],
    'NH': [('Manchester', '03101'), ('Nashua', '03060'), ('Concord', '03301'), ('Derry', '03038'), ('Rochester', '03867'), ('Salem', '03079'), ('Dover', '03820'), ('Merrimack', '03054'), ('Hudson', '03051'), ('Londonderry', '03053'), ('Keene', '03431'), ('Portsmouth', '03801'), ('Laconia', '03246')],
    'NJ': [('Newark', '07101'), ('Jersey City', '07302'), ('Paterson', '07501'), ('Elizabeth', '07201'), ('Edison', '08817'), ('Woodbridge', '07095'), ('Lakewood', '08701'), ('Toms River', '08753'), ('Hamilton', '08690'), ('Trenton', '08608'), ('Clifton', '07011'), ('Camden', '08101'), ('Brick', '08723'), ('Passaic', '07055')],
    'NM': [('Albuquerque', '87101'), ('Las Cruces', '88001'), ('Rio Rancho', '87124'), ('Santa Fe', '87501'), ('Roswell', '88201'), ('Farmington', '87401'), ('South Valley', '87105'), ('Hobbs', '88240'), ('Alamogordo', '88310'), ('Clovis', '88101'), ('Gallup', '87301'), ('Deming', '88030'), ('Silver City', '88061')],
    'NY': [('New York', '10001'), ('Buffalo', '14201'), ('Rochester', '14601'), ('Yonkers', '10701'), ('Syracuse', '13201'), ('Albany', '12201'), ('New Rochelle', '10801'), ('Mount Vernon', '10550'), ('Schenectady', '12301'), ('Utica', '13501'), ('White Plains', '10601'), ('Hempstead', '11550'), ('Watertown', '13601'), ('Oswego', '13126'), ('Glens Falls', '12801')],
    'NC': [('Charlotte', '28201'), ('Raleigh', '27601'), ('Greensboro', '27401'), ('Winston-Salem', '27101'), ('Durham', '27701'), ('Fayetteville', '28301'), ('Cary', '27511'), ('Wilmington', '28401'), ('High Point', '27260'), ('Greenville', '27834'), ('Asheville', '28801'), ('Concord', '28025'), ('Chapel Hill', '27514'), ('Boone', '28607')],
    'ND': [('Fargo', '58102'), ('Bismarck', '58501'), ('Grand Forks', '58201'), ('Minot', '58701'), ('West Fargo', '58078'), ('Williston', '58801'), ('Dickinson', '58601'), ('Mandan', '58554'), ('Jamestown', '58401'), ('Wahpeton', '58075'), ('Devils Lake', '58301'), ('Valley City', '58072'), ('Bottineau', '58318')],
    'OH': [('Columbus', '43201'), ('Cleveland', '44101'), ('Cincinnati', '45201'), ('Toledo', '43601'), ('Akron', '44301'), ('Dayton', '45401'), ('Parma', '44129'), ('Canton', '44701'), ('Youngstown', '44501'), ('Lorain', '44052'), ('Hamilton', '45011'), ('Springfield', '45501'), ('Kettering', '45429'), ('Euclid', '44119'), ('Lakewood', '44107')],
    'OK': [('Oklahoma City', '73101'), ('Tulsa', '74101'), ('Norman', '73069'), ('Broken Arrow', '74011'), ('Lawton', '73501'), ('Edmond', '73003'), ('Moore', '73160'), ('Midwest City', '73110'), ('Enid', '73701'), ('Stillwater', '74074'), ('Muskogee', '74401'), ('Bartlesville', '74003'), ('Durant', '74701'), ('Ardmore', '73401')],
    'OR': [('Portland', '97201'), ('Salem', '97301'), ('Eugene', '97401'), ('Gresham', '97030'), ('Hillsboro', '97123'), ('Beaverton', '97005'), ('Bend', '97701'), ('Medford', '97501'), ('Springfield', '97477'), ('Corvallis', '97330'), ('Albany', '97321'), ('Milwaukie', '97222'), ('Klamath Falls', '97601'), ('Pendleton', '97801')],
    'PA': [('Philadelphia', '19101'), ('Pittsburgh', '15201'), ('Allentown', '18101'), ('Erie', '16501'), ('Reading', '19601'), ('Scranton', '18501'), ('Bethlehem', '18015'), ('Lancaster', '17601'), ('Harrisburg', '17101'), ('Altoona', '16601'), ('York', '17401'), ('State College', '16801'), ('Lehighton', '18235'), ('Wilkes-Barre', '18701')],
    'RI': [('Providence', '02901'), ('Warwick', '02886'), ('Cranston', '02910'), ('Pawtucket', '02860'), ('East Providence', '02914'), ('Woonsocket', '02895'), ('Coventry', '02816'), ('Cumberland', '02864'), ('North Providence', '02904'), ('South Kingstown', '02879'), ('West Warwick', '02893'), ('Johnston', '02919'), ('Newport', '02840')],
    'SC': [('Columbia', '29201'), ('Charleston', '29401'), ('North Charleston', '29405'), ('Mount Pleasant', '29464'), ('Rock Hill', '29730'), ('Greenville', '29601'), ('Summerville', '29483'), ('Sumter', '29150'), ('Hilton Head Island', '29926'), ('Florence', '29501'), ('Spartanburg', '29301'), ('Myrtle Beach', '29577'), ('Aiken', '29801'), ('Beaufort', '29902')],
    'SD': [('Sioux Falls', '57101'), ('Rapid City', '57701'), ('Aberdeen', '57401'), ('Brookings', '57006'), ('Watertown', '57201'), ('Mitchell', '57301'), ('Yankton', '57078'), ('Pierre', '57501'), ('Box Elder', '57719'), ('Huron', '57350'), ('Spearfish', '57783'), ('Vermillion', '57069'), ('Dell Rapids', '57022')],
    'TN': [('Nashville', '37201'), ('Memphis', '38101'), ('Knoxville', '37901'), ('Chattanooga', '37401'), ('Clarksville', '37040'), ('Murfreesboro', '37127'), ('Franklin', '37064'), ('Jackson', '38301'), ('Johnson City', '37601'), ('Bartlett', '38133'), ('Hendersonville', '37075'), ('Kingsport', '37660'), ('Knoxville', '37901'), ('Cleveland', '37311')],
    'TX': [('Houston', '77001'), ('San Antonio', '78201'), ('Dallas', '75201'), ('Austin', '78701'), ('Fort Worth', '76101'), ('El Paso', '79901'), ('Arlington', '76001'), ('Corpus Christi', '78401'), ('Plano', '75023'), ('Laredo', '78040'), ('Lubbock', '79401'), ('Garland', '75040'), ('Irving', '75014'), ('Amarillo', '79101'), ('Grand Prairie', '75050'), ('Brownsville', '78520'), ('Pasadena', '77501'), ('McKinney', '75069'), ('Mesquite', '75149'), ('Killeen', '76541'), ('Frisco', '75034'), ('McAllen', '78501'), ('Waco', '76701'), ('Carrollton', '75006'), ('Midland', '79701'), ('Denton', '76201'), ('Abilene', '79601'), ('Beaumont', '77701'), ('Round Rock', '78664'), ('Odessa', '79761'), ('Galveston', '77550'), ('Longview', '75601'), ('Tyler', '75701')],
    'UT': [('Salt Lake City', '84101'), ('West Valley City', '84119'), ('Provo', '84601'), ('West Jordan', '84084'), ('Orem', '84057'), ('Sandy', '84070'), ('Ogden', '84401'), ('St. George', '84770'), ('Layton', '84040'), ('South Jordan', '84095'), ('Lehi', '84043'), ('Millcreek', '84106'), ('Moab', '84532'), ('Park City', '84060')],
    'VT': [('Burlington', '05401'), ('Essex', '05452'), ('Rutland', '05701'), ('Colchester', '05446'), ('South Burlington', '05403'), ('Brattleboro', '05301'), ('Montpelier', '05601'), ('St. Johnsbury', '05819'), ('Newport', '05855'), ('Vergennes', '05491'), ('Morrisville', '05661'), ('Swanton', '05488'), ('Barre', '05641')],
    'VA': [('Virginia Beach', '23450'), ('Norfolk', '23510'), ('Chesapeake', '23320'), ('Arlington', '22201'), ('Richmond', '23218'), ('Newport News', '23601'), ('Alexandria', '22301'), ('Hampton', '23661'), ('Roanoke', '24011'), ('Portsmouth', '23701'), ('Suffolk', '23432'), ('Lynchburg', '24501'), ('Blacksburg', '24060'), ('Charlottesville', '22901')],
    'WA': [('Seattle', '98101'), ('Spokane', '99201'), ('Tacoma', '98401'), ('Vancouver', '98660'), ('Bellevue', '98004'), ('Kent', '98030'), ('Everett', '98201'), ('Renton', '98055'), ('Yakima', '98901'), ('Federal Way', '98003'), ('Spokane Valley', '99212'), ('Bellingham', '98225'), ('Olympia', '98501'), ('Bremerton', '98310')],
    'WV': [('Charleston', '25301'), ('Huntington', '25701'), ('Parkersburg', '26101'), ('Morgantown', '26501'), ('Wheeling', '26003'), ('Weirton', '26062'), ('Fairmont', '26554'), ('Martinsburg', '25401'), ('Beckley', '25801'), ('Clarksburg', '26301'), ('South Charleston', '25309'), ('St. Albans', '25177'), ('Bluefield', '24701'), ('Princeton', '24740')],
    'WI': [('Milwaukee', '53201'), ('Madison', '53701'), ('Green Bay', '54301'), ('Kenosha', '53140'), ('Racine', '53401'), ('Appleton', '54911'), ('Waukesha', '53186'), ('Eau Claire', '54701'), ('Oshkosh', '54901'), ('Janesville', '53545'), ('West Allis', '53214'), ('La Crosse', '54601'), ('Sheboygan', '53081'), ('Fond du Lac', '54935')],
    'WY': [('Cheyenne', '82001'), ('Casper', '82601'), ('Laramie', '82070'), ('Gillette', '82716'), ('Rock Springs', '82901'), ('Sheridan', '82801'), ('Green River', '82935'), ('Evanston', '82930'), ('Riverton', '82501'), ('Jackson', '83001'), ('Cody', '82414'), ('Rawlins', '82301')],
}

# Expand city choices to 100 for the population-largest states.
LARGEST_STATES_100 = {'CA', 'TX', 'FL', 'NY', 'PA', 'IL', 'OH', 'GA', 'NC', 'MI'}
STATE_FIPS = {
    'CA': '06', 'TX': '48', 'FL': '12', 'NY': '36', 'PA': '42',
    'IL': '17', 'OH': '39', 'GA': '13', 'NC': '37', 'MI': '26',
}

class WeatherApp:
    """
    RMAC Weather Dashboard Application.

    A comprehensive weather visualization tool that displays forecasts, current conditions,
    and historical data using NOAA and Open-Meteo APIs. Features interactive legend toggles,
    dynamic data visualization with Matplotlib, and customizable UI elements.

    Key Features:
    - Multi-day weather forecasts with temperature, humidity, wind, and pressure data
    - Interactive legend for toggling data series visibility
    - Weather condition overlays (rain, snow, fog) with probability-based shading
    - Tide predictions and moon phase display
    - Air quality information
    - Zip code-based location input
    """

    LEFT_COL_WIDTH = 330
    SIDE_WRAP = 300
    LEFT_COL_WIDTH = 330
    SIDE_WRAP = 300

    # ============ INITIALIZATION ============

    def __init__(s, r):
        """
        Initialize the WeatherApp with the main Tkinter root window.

        Args:
            r: Tkinter root window instance
        """
        s.r = r
        fn = os.path.basename(sys.argv[0]) if sys.argv and sys.argv[0] else 'weather_app.py'
        r.title(f"RMAC Weather Dashboard 2.8.3 — {fn}")
        r.geometry('1400x900'); r.configure(bg='#fff')
        s.airnow_api_key = os.environ.get("AIRNOW_API_KEY", "")
        s.pressure_unit = 'hPa'; s._primary_unit_override = 'F'
        s.dew_visible = False  # Default: Dewpoint off
        s.pressure_visible = False  # Default: Pressure off
        s.ef = s._ef(); s._ui()

    # ============ UI SETUP ============

    def _ef(s):
        """
        Initialize emoji font properties for weather icons.

        Returns:
            FontProperties object for emoji fonts, or None if not available
        """
        preferred = ('Segoe UI Emoji','Apple Color Emoji','Noto Color Emoji','Twitter Color Emoji','EmojiOne Color','Segoe UI Symbol')
        try:
            available = {f.name for f in fm.fontManager.ttflist}
            for name in preferred:
                if name in available: return fm.FontProperties(family=name)
        except Exception: pass
        return None

    def _ui(s):
        """
        Set up the main user interface components.
        Creates the control frame with datasource label and zip code input.
        """
        cf = tk.Frame(s.r, bg='#f5f5f5', pady=8, relief='flat'); cf.pack(fill='x')
        tk.Label(cf, text='NOAA Weather Datasource', font=('Helvetica',14), bg='#f5f5f5', fg='#333').pack(side='left', padx=20)

        tk.Label(cf, text='Zip Code:', font=('Helvetica',10), bg='#f5f5f5', fg='#666').pack(side='left', padx=(30,5))
        s.z = tk.Entry(cf, font=('Helvetica',10), width=8, relief='solid', borderwidth=1); s.z.pack(side='left', padx=5)
        s.z.bind('<Return>', lambda e: s.get_weather())

        # Add dropdown button for zip code selection
        tk.Button(cf, text='▼', font=('Helvetica',8), bg='#f5f5f5', fg='#666', relief='flat', borderwidth=0,
                  command=s._show_zip_menu, cursor='hand2').pack(side='left', padx=(0,5))

        # Zip-only: no City/State, no Use My Location
        tk.Button(cf, text='Update', font=('Helvetica',10), bg='#333', fg='white',
                  command=s.get_weather, cursor='hand2', padx=15, relief='flat', borderwidth=0).pack(side='left', padx=10)

        s.m = tk.Frame(s.r, bg='#fff'); s.m.pack(fill='both', expand=True, padx=20, pady=10)

    # ============ DATA FETCHING ============

    def get_weather(s, mode=None):
        """
        Main method to fetch and display weather data for a given zip code.

        Args:
            mode: Optional parameter for future use (currently unused)
        """
        z = (s.z.get().strip() if hasattr(s,'z') else '')
        for w in s.m.winfo_children(): w.destroy()
        ld = tk.Label(s.m, text='Loading weather data...', font=('Helvetica',12), bg='#fff', fg='#666'); ld.pack(pady=50)
        s.r.update()
        try:
            if not (z.isdigit() and len(z)==5): raise Exception('Please enter a valid 5-digit zip code')
            lat,lon,city,state = s._coords(z)
            p = s._noaa_forecast(lat,lon)
            h = s._noaa_hourly(lat,lon)
            a = s._aq(z)
            ld.destroy(); s._dash(p,h,a,city,state,z,lat,lon)
        except Exception as e:
            ld.destroy(); messagebox.showerror('Error', f"Could not retrieve weather data:\n{e}")

    def _coords(s, z):
        """
        Get latitude and longitude coordinates for a zip code using Zippopotam API.

        Args:
            z: 5-digit zip code string

        Returns:
            tuple: (latitude, longitude, city_name, state_abbreviation)
        """
        d=requests.get(f'https://api.zippopotam.us/us/{z}', timeout=10)
        if d.status_code!=200: raise Exception('Invalid zip code')
        j=d.json()['places'][0]
        return float(j['latitude']), float(j['longitude']), j['place name'], j['state abbreviation']

    def _noaa_points(s, lat, lon):
        """
        Get NOAA weather station information for given coordinates.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            tuple: (properties dict, headers dict)
        """
        h={'User-Agent':'WeatherDashboard/2.0'}
        r=requests.get(f'https://api.weather.gov/points/{lat},{lon}', headers=h, timeout=10)
        if r.status_code!=200: raise Exception('NOAA API unavailable')
        return r.json()['properties'], h

    def _noaa_forecast(s, lat, lon):
        """
        Fetch NOAA forecast data for the given location.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            list: Forecast periods data
        """
        p,h=s._noaa_points(lat,lon)
        return requests.get(p['forecast'], headers=h, timeout=10).json()['properties']['periods']

    def _noaa_hourly(s, lat, lon):
        """
        Fetch hourly weather data from Open-Meteo API.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            list: Hourly weather data periods
        """
        url='https://api.open-meteo.com/v1/forecast'
        params={'latitude':lat,'longitude':lon,
                'hourly':'temperature_2m,relative_humidity_2m,dew_point_2m,weather_code,wind_speed_10m,surface_pressure,uv_index',
                'temperature_unit':'fahrenheit','wind_speed_unit':'mph','timezone':'auto'}
        r=requests.get(url, params=params, timeout=10)
        if r.status_code!=200: raise Exception('Open-Meteo API unavailable')
        data=r.json()['hourly']
        periods=[]
        uv_list=data.get('uv_index') if isinstance(data.get('uv_index'),list) else None
        for i in range(min(240, len(data['time']))):
            uv_val = uv_list[i] if uv_list is not None and i < len(uv_list) else None
            periods.append({
                'startTime':data['time'][i],
                'temperature':int(data['temperature_2m'][i]),
                'temperatureUnit':'F',
                'relativeHumidity':{'value':data['relative_humidity_2m'][i]},
                'dewpoint':{'value':(data['dew_point_2m'][i]-32)*5/9},
                'windSpeed':f"{int(data['wind_speed_10m'][i])} mph",
                'barometricPressure':{'value':data['surface_pressure'][i]},
                'uvIndex': uv_val,
                'weatherCode': (data.get('weather_code',[None]*len(data['time']))[i] if isinstance(data.get('weather_code'),list) else None),
            })
        return periods

    def _aq(s, z):
        """
        Fetch air quality data for the given zip code using AirNow API.

        Args:
            z: 5-digit zip code string

        Returns:
            list: Air quality data or None if unavailable
        """
        if s.airnow_api_key=='YOUR_API_KEY_HERE': return None
        try:
            r=requests.get('https://www.airnowapi.org/aq/observation/zipCode/current/',
                           params={'format':'application/json','zipCode':z,'API_KEY':s.airnow_api_key}, timeout=10)
            if r.status_code==200:
                data=r.json()
                if isinstance(data, list): return [x for x in data if isinstance(x,dict)]
        except Exception: pass
        return None

    # ============ UI COMPONENTS ============

    def _dash(s, p, h, a, city, state, z, lat, lon):
        """
        Create the main dashboard layout with plot and side panels.

        Args:
            p: NOAA forecast periods
            h: Hourly weather data
            a: Air quality data
            city, state, z: Location information
            lat, lon: Coordinates
        """
        cf = tk.Frame(s.m, bg='#fff'); cf.pack(fill='both', expand=True)
        lf = tk.Frame(cf, bg='#fff', width=s.LEFT_COL_WIDTH); s._lf=lf
        lf.pack(side='left', anchor='nw', padx=(0,2), fill='y'); lf.pack_propagate(False)
        cp_now = s._current_period(p); ch_now = s._nearest_hour(h)
        rf = tk.Frame(cf, bg='#fff'); rf.pack(side='left', fill='both', expand=True)
        s._plot(rf, h, p, lat, lon)
        s._legend_panel(lf)
        s._side_panel(lf, p)
        s._current(lf, cp_now, ch_now, a, city, state, z)
        try: s._apply_left_width()
        except Exception: pass


    # ============ UTILITIES ============

    def _hex_to_rgb01(s,hx):
        """Convert hex color string to RGB tuple (0-1 range)."""
        hx=hx.strip().lstrip('#')
        if len(hx)==3: hx=''.join([c*2 for c in hx])
        return (int(hx[0:2],16)/255.0, int(hx[2:4],16)/255.0, int(hx[4:6],16)/255.0)

    def _complement_rgba(s,hx,alpha=ALPHA_BACKPLATE):
        """Create complementary color with given alpha."""
        r,g,b=s._hex_to_rgb01(hx); h,sat,val=colorsys.rgb_to_hsv(r,g,b); h=(h+0.5)%1.0
        rc,gc,bc=colorsys.hsv_to_rgb(h,sat,val); return (rc,gc,bc,alpha)

    def _label_back(s, base_hex, alpha=ALPHA_BACKPLATE, pad=0.20):
        """Create background box style for labels."""
        return dict(boxstyle='round,pad='+str(pad), facecolor=s._complement_rgba(base_hex, alpha), edgecolor='none')

    def _rgba_with_alpha(s, rgba, a_new):
        """Apply new alpha to existing RGBA tuple."""
        r,g,b,_ = rgba; return (r, g, b, max(0.0, min(0.75, a_new)))  # clamp to [0, 0.75]

    def _apply_left_width(s, min_w=300, max_w=420, pad=24):
        """Dynamically adjust left panel width based on content."""
        measured=getattr(s,'_wanted_left_width',None)
        if measured is None:
            try: measured=s._lf.winfo_reqwidth()
            except Exception: measured=min_w
        target=int(max(min_w, min(max_w, measured+pad)))
        try: s._lf.configure(width=target)
        except Exception: pass
        try: s.SIDE_WRAP=max(180, target-30)
        except Exception: s.SIDE_WRAP=300
        return target

    def _nearest_hour(s, hours):
        """Find the hourly data point closest to current time."""
        if not hours: return None
        now=datetime.now(); best,best_diff=None,None
        for x in hours:
            try: dt=s._to_local_naive(x['startTime'])
            except Exception: continue
            diff=abs((dt-now).total_seconds())
            if best_diff is None or diff<best_diff: best_diff,best=diff,x
        return best if best is not None else hours[0]

    def _current_period(s, periods):
        """Find the current forecast period based on current time."""
        if not periods: return None
        now=datetime.now()
        for per in periods:
            try:
                st=s._to_local_naive(per['startTime'])
                et=s._to_local_naive(per.get('endTime') or per.get('EndTime') or per['startTime'])
                if st<=now<et: return per
            except Exception: pass
        return periods[0]

    def _primary_temp_unit(s, zip_text): return 'F'

    def _fmt_temp_pair(s, value_f, primary='F'):
        """Format temperature with both F and C values."""
        if value_f is None: return '—'
        value_c=(value_f-32)*5/9
        return f"{round(value_f)}°F ({round(value_c)}°C)" if primary.upper()=='F' else f"{round(value_c)}°C ({round(value_f)}°F)"

    def _fmt_dp_pair(s, value_c, primary='F'):
        """Format dewpoint with both F and C values."""
        if value_c is None: return '—'
        value_f=value_c*9/5+32
        return f"{round(value_f)}°F ({round(value_c)}°C)" if primary.upper()=='F' else f"{round(value_c)}°C ({round(value_f)}°F)"

    def _city_cache_path(s):
        """Path to persistent expanded-city cache."""
        return os.path.join(os.path.dirname(__file__), 'data', 'state_city_cache.json')

    def _load_city_cache(s):
        """Load cached expanded city lists from disk once per app session."""
        if hasattr(s, '_city_cache') and isinstance(s._city_cache, dict):
            return s._city_cache
        cache_path = s._city_cache_path()
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                s._city_cache = json.load(f)
                if not isinstance(s._city_cache, dict):
                    s._city_cache = {}
        except Exception:
            s._city_cache = {}
        return s._city_cache

    def _save_city_cache(s):
        """Persist expanded city lists for faster future loads."""
        cache = s._load_city_cache()
        cache_path = s._city_cache_path()
        try:
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache, f, indent=2)
        except Exception:
            pass

    def _normalize_place_name(s, raw_name):
        """Normalize Census place names to cleaner city labels."""
        name = (raw_name or '').strip()
        for suffix in (' city', ' town', ' village', ' borough', ' municipality', ' CDP'):
            if name.endswith(suffix):
                name = name[:-len(suffix)].strip()
        return name

    def _zip_for_city_state(s, city_name, state_code):
        """Resolve a representative ZIP using Zippopotam city lookup."""
        try:
            u = f"https://api.zippopotam.us/us/{state_code.lower()}/{quote(city_name)}"
            r = requests.get(u, timeout=4)
            if r.status_code != 200:
                return None
            data = r.json()
            places = data.get('places', []) if isinstance(data, dict) else []
            if not places:
                return None
            z = places[0].get('post code', '').strip()
            return z if (z.isdigit() and len(z) == 5) else None
        except Exception:
            return None

    def _build_expanded_state_city_list(s, state_code, base_cities, limit=100):
        """Build up to `limit` cities for large states using Census + Zippopotam."""
        # Start with existing curated list and keep order.
        results = []
        seen_city = set()
        for city, z in base_cities:
            c = (city or '').strip()
            if c and c.lower() not in seen_city and isinstance(z, str) and len(z) == 5 and z.isdigit():
                results.append((c, z))
                seen_city.add(c.lower())
            if len(results) >= limit:
                return results[:limit]

        fips = STATE_FIPS.get(state_code)
        if not fips:
            return results[:limit]

        try:
            census_url = 'https://api.census.gov/data/2023/acs/acs5'
            params = {'get': 'NAME,B01003_001E', 'for': 'place:*', 'in': f'state:{fips}'}
            r = requests.get(census_url, params=params, timeout=8)
            if r.status_code != 200:
                return results[:limit]
            rows = r.json()
            if not isinstance(rows, list) or len(rows) < 2:
                return results[:limit]

            candidates = []
            for row in rows[1:]:
                if not isinstance(row, list) or len(row) < 2:
                    continue
                raw = row[0].split(',')[0].strip()
                city = s._normalize_place_name(raw)
                if not city or city.lower() in seen_city:
                    continue
                try:
                    pop = int(float(row[1]))
                except Exception:
                    pop = 0
                candidates.append((city, pop))

            candidates.sort(key=lambda x: x[1], reverse=True)
            # Probe only as many candidates as needed to cap initial wait.
            for city, _ in candidates[:200]:
                z = s._zip_for_city_state(city, state_code)
                if not z:
                    continue
                if city.lower() in seen_city:
                    continue
                results.append((city, z))
                seen_city.add(city.lower())
                if len(results) >= limit:
                    break
        except Exception:
            pass

        return results[:limit]

    def _cities_for_state_ui(s, state_code):
        """Return city list for state; expands to 100 for largest states."""
        base = MAJOR_CITIES.get(state_code, [])
        if state_code not in LARGEST_STATES_100:
            return base

        cache = s._load_city_cache()
        cached = cache.get(state_code)
        if isinstance(cached, list):
            cleaned = []
            for item in cached:
                if isinstance(item, list) and len(item) == 2:
                    city, z = item[0], item[1]
                elif isinstance(item, tuple) and len(item) == 2:
                    city, z = item
                else:
                    continue
                if isinstance(city, str) and isinstance(z, str) and len(z) == 5 and z.isdigit():
                    cleaned.append((city, z))
            if len(cleaned) >= 100:
                return cleaned[:100]

        expanded = s._build_expanded_state_city_list(state_code, base, limit=100)
        if len(expanded) > len(base):
            cache[state_code] = expanded
            s._save_city_cache()
        return expanded

    def _show_zip_menu(s):
        """Show a popup menu for selecting zip codes by state and city."""
        try:
            # Create popup window
            popup = tk.Toplevel(s.r)
            popup.title("Select Location")
            popup.geometry("500x700")
            popup.resizable(True, True)
            popup.transient(s.r)
            popup.grab_set()

            # State selection frame
            state_frame = tk.Frame(popup)
            state_frame.pack(fill='x', padx=10, pady=10)

            tk.Label(state_frame, text="Select State:", font=('Helvetica', 10, 'bold')).pack(anchor='w')

            # State listbox
            state_lb = tk.Listbox(state_frame, height=10, font=('Helvetica', 9), bg='white', fg='black', relief='solid', borderwidth=1)
            state_lb.pack(fill='x', pady=(5,0))

            # Populate states
            states = sorted(MAJOR_CITIES.keys())
            for state in states:
                state_lb.insert(tk.END, state)

            # City selection frame
            city_frame = tk.Frame(popup)
            city_frame.pack(fill='both', expand=True, padx=10, pady=10)

            tk.Label(city_frame, text="Select City:", font=('Helvetica', 10, 'bold')).pack(anchor='w', pady=(0, 5))

            # City listbox (simplified - no scrollbar for now)
            city_lb = tk.Listbox(city_frame, height=25, font=('Courier', 10), bg='white', fg='black', relief='raised', borderwidth=2, selectmode='single')
            city_lb.pack(fill='both', expand=True)

            # Action buttons (moved to state frame to avoid packing conflicts)
            # removed duplicate buttons from action_frame

            current_cities = []

            def load_cities(event=None):
                """Populate city list for the selected state."""
                nonlocal current_cities
                city_lb.delete(0, tk.END)

                selection = state_lb.curselection()
                if not selection:
                    current_cities = []
                    return

                state_code = states[selection[0]]
                city_lb.insert(tk.END, 'Loading cities...')
                city_lb.update_idletasks()
                current_cities = sorted(
                    s._cities_for_state_ui(state_code),
                    key=lambda x: (x[0] or '').lower()
                )
                city_lb.delete(0, tk.END)

                for city, zip_code in current_cities:
                    city_lb.insert(tk.END, f"{city} ({zip_code})")
                
                if current_cities:
                    city_lb.selection_clear(0, tk.END)
                    city_lb.selection_set(0)
                    city_lb.see(0)

            def select_city(event=None):
                """Set zip code and close popup when city is selected."""
                selection = city_lb.curselection()
                city, zip_code = None, None

                if selection:
                    idx = selection[0]
                    if 0 <= idx < len(current_cities):
                        city, zip_code = current_cities[idx]

                if zip_code is None and selection:
                    text = city_lb.get(selection[0])
                    if '(' in text and text.endswith(')'):
                        zip_code = text[text.rfind('(')+1:-1].strip()

                if not zip_code:
                    return

                s.z.delete(0, tk.END)
                s.z.insert(0, zip_code)
                popup.destroy()
                s.get_weather()

            # Double-click event bindings
            state_lb.bind('<Double-Button-1>', load_cities)
            city_lb.bind('<Double-Button-1>', select_city)

            # Action buttons (optional - for accessibility)
            btn_frame = tk.Frame(state_frame)
            btn_frame.pack(side='left', padx=4, pady=4)
            tk.Button(btn_frame, text='Load cities', font=('Helvetica', 9), command=load_cities, cursor='hand2').pack(side='left', padx=2)
            tk.Button(btn_frame, text='Select', font=('Helvetica', 9), command=lambda: select_city(), cursor='hand2', bg='#333', fg='white').pack(side='left', padx=2)
            tk.Button(btn_frame, text='Cancel', font=('Helvetica', 9), command=popup.destroy, cursor='hand2').pack(side='left', padx=2)

            # Optionally populate the first state automatically
            if states:
                state_lb.selection_set(0)
                load_cities()

            # Instructions at bottom
            instr_frame = tk.Frame(popup)
            instr_frame.pack(fill='x', padx=10, pady=(0, 10))
            tk.Label(instr_frame, text="Double-click state to load cities • Double-click city to select & refresh", font=('Helvetica', 8), fg='#666').pack()

        except Exception as e:
            print(f"Error showing zip menu: {e}")

    def _current(s, par, cp, ch, a, city, state, z):
        """
        Display current weather conditions in the left panel.

        Args:
            par: Parent frame
            cp: Current forecast period
            ch: Current hourly data
            a: Air quality data
            city, state, z: Location info
        """
        f=tk.Frame(par, bg='#fff'); f.pack(anchor='nw')
        tk.Label(f, text=f"{city}, {state}", font=('Helvetica',13,'bold'), bg='#fff', fg='#333').pack(anchor='w')
        tk.Label(f, text=z, font=('Helvetica',9), bg='#fff', fg='#999').pack(anchor='w', pady=(0,2))
        tk.Label(f, text=datetime.now().strftime('%B %d, %I:%M %p'), font=('Helvetica',9), bg='#fff', fg='#999').pack(anchor='w', pady=(0,2))
        data_dt=None
        if ch and 'startTime' in ch:
            try: data_dt=s._to_local_naive(ch['startTime'])
            except Exception: data_dt=None
        tk.Label(f, text=(f"Data Time: {data_dt.strftime('%B %d, %I:%M %p')}" if data_dt else 'Data Time: —'),
                 font=('Helvetica',9), bg='#fff', fg='#999').pack(anchor='w', pady=(0,15))

        primary_u='F'
        big_temp_f = ch.get('temperature') if ch else (cp.get('temperature') if cp else None)
        pair_text = s._fmt_temp_pair(big_temp_f, primary=primary_u)
        max_px=273; size_hi,size_lo=56,34; chosen=size_lo
        for sz in range(size_hi, size_lo-1, -1):
            ft=tkFont.Font(family='Helvetica', size=sz, weight='bold')
            if ft.measure(pair_text)<=max_px: chosen=sz; break
        big_lbl=tk.Label(f, text=pair_text, font=('Helvetica',chosen,'bold'), bg='#fff', fg='#000'); big_lbl.pack(anchor='w', pady=(0,10))
        try: f.update_idletasks(); s._wanted_left_width=max(big_lbl.winfo_reqwidth(),0)
        except Exception: s._wanted_left_width=320

        d=tk.Frame(f, bg='#fff'); d.pack(anchor='w', pady=(4,0))
        ws, wd = (ch.get('windSpeed','N/A') if ch else 'N/A'), (ch.get('windDirection','N/A') if ch else 'N/A')
        tk.Label(d, text='Wind', font=('Helvetica',9), bg='#fff', fg='#999').grid(row=0,column=0, sticky='w', pady=2)
        tk.Label(d, text=f"{ws} {wd}", font=('Helvetica',10), bg='#fff', fg='#333').grid(row=0,column=1, sticky='w', padx=(10,0), pady=2)
        hu = (ch.get('relativeHumidity',{}).get('value','N/A') if ch else 'N/A')
        tk.Label(d, text='Humidity', font=('Helvetica',9), bg='#fff', fg='#999').grid(row=1,column=0, sticky='w', pady=2)
        tk.Label(d, text=f"{hu}%", font=('Helvetica',10), bg='#fff', fg='#333').grid(row=1,column=1, sticky='w', padx=(10,0), pady=2)
        dp_c = ch.get('dewpoint',{}).get('value') if ch else None
        tk.Label(d, text='Dewpoint', font=('Helvetica',9), bg='#fff', fg='#999').grid(row=2,column=0, sticky='w', pady=2)
        tk.Label(d, text=s._fmt_dp_pair(dp_c, primary=primary_u), font=('Helvetica',10), bg='#fff', fg='#333').grid(row=2,column=1, sticky='w', padx=(10,0), pady=2)
        bp_val = ch.get('barometricPressure',{}).get('value') if ch else None
        if bp_val is not None:
            disp = s._pressure(bp_val)
            tk.Label(d, text='Pressure', font=('Helvetica',9), bg='#fff', fg='#999').grid(row=3,column=0, sticky='w', pady=(10,2))
            tk.Label(d, text=s._format_pressure_display(disp), font=('Helvetica',10), bg='#fff', fg='#333').grid(row=3,column=1, sticky='w', padx=(10,0), pady=(10,2))
        uv = ch.get('uvIndex') if ch else None
        tk.Label(d, text='UV Index', font=('Helvetica',9), bg='#fff', fg='#999').grid(row=4,column=0, sticky='w', pady=2)
        tk.Label(d, text=('—' if uv is None else f"{uv:.1f}" if isinstance(uv,(int,float)) else str(uv)),
                 font=('Helvetica',10), bg='#fff', fg='#333').grid(row=4,column=1, sticky='w', padx=(10,0), pady=2)
        aq, cat = None, None
        if a and isinstance(a,list) and a:
            aq, cat = a[0].get('AQI',None), a[0].get('Category',{}).get('Name','Unknown')
            tk.Label(d, text='Air Quality', font=('Helvetica',9), bg='#fff', fg='#999').grid(row=5,column=0, sticky='w', pady=(10,2))
            tk.Label(d, text=('N/A' if aq is None else f"{aq} ({cat})"),
                     font=('Helvetica',10), bg='#fff', fg='#333').grid(row=5,column=1, sticky='w', padx=(10,0), pady=(10,2))
        tk.Label(d, text='Air Clarity', font=('Helvetica',9), bg='#fff', fg='#999').grid(row=6,column=0, sticky='w', pady=(0,2))
        tk.Label(d, text=('—' if aq is None else f"{max(0, min(100, round(100*(1-float(aq)/500.0))))}/100"),
                 font=('Helvetica',10), bg='#fff', fg='#333').grid(row=6,column=1, sticky='w', padx=(10,0), pady=(0,6))

    def _side_panel(s, parent, periods):
        """
        Create the side panel with Today/Tonight weather summaries and moon phase.

        Args:
            parent: Parent frame
            periods: NOAA forecast periods
        """
        wrap = tk.Frame(parent, bg='#fff'); wrap.pack(anchor='nw', pady=(20,0), fill='x')
        today = s._find_period(periods, want_night=False)
        tonight = s._find_period(periods, want_night=True)
        box = tk.Frame(wrap, bg='#fff'); box.pack(anchor='w', fill='x')

        def row(lbl, per, show_moon):
            """Helper to create a weather summary row."""
            if not per: return
            sf = per.get('shortForecast','')
            dt = s._to_local_naive(per.get('startTime', datetime.now().isoformat()))
            r = tk.Frame(box, bg='#fff'); r.pack(anchor='w', pady=(0,8), fill='x')
            header = tk.Frame(r, bg='#fff'); header.grid(row=0, column=0, sticky='w')
            tk.Label(header, text=lbl, font=('Helvetica',10,'bold'), bg='#fff', fg='#333').pack(side='left', padx=(0,6))
            tk.Label(header, text=s._wx_icon(sf), font=('Helvetica',18), bg='#fff', fg='#000').pack(side='left')
            if show_moon:
                moon_dt = datetime(dt.year, dt.month, dt.day, 23, 0, 0)
                tk.Label(header, text=s._moon(moon_dt), font=('Helvetica',24), bg='#fff', fg='#000').pack(side='left', padx=(8,0))
            tk.Label(r, text=sf, font=('Helvetica',10), bg='#fff', fg='#333', padx=0, pady=0, borderwidth=0,
                     relief='flat', justify='left', wraplength=s.SIDE_WRAP).grid(row=1, column=0, sticky='w', pady=(2,0))

        row('Today', today, show_moon=False)
        row('Tonight', tonight, show_moon=True)

    def _legend_panel(s, parent):
        """
        Create the interactive legend panel with toggle buttons for data series.

        Args:
            parent: Parent frame
        """
        wrapper = tk.Frame(parent, bg='#fff'); wrapper.pack(anchor='w', pady=(4,12), fill='x')
        tk.Label(wrapper, text='Legend', font=('Helvetica',14,'bold'), bg='#fff', fg='#333').pack(anchor='w', pady=(0,6))

        def add_item(label_text, color, style, width, line_obj, initial_visible=True):
            """Helper to add a legend item with toggle functionality."""
            if line_obj is None:
                return
            # Set initial state based on initial_visible parameter
            if not initial_visible:
                line_obj.set_visible(False)
            row = tk.Frame(wrapper, bg='#fff')
            row.pack(anchor='w', pady=2, fill='x')

            # Right‑justified text label
            lbl = tk.Label(
                row, text=label_text,
                font=('Helvetica', 10),
                bg='#fff', fg='#333',
                anchor='e', justify='right'
            )
            lbl.pack(side='left', fill='x', expand=True, padx=(0, 6))

            # Swatch (color line)
            c = tk.Canvas(row, width=48, height=20, bg='#fff', highlightthickness=0)
            c.pack(side='left', padx=(0, 6))
            dash = (6,3) if style == '--' else (2,4) if style == ':' else None
            c.create_line(4,10,44,10, fill=color, width=4, dash=dash)

            # Toggle button
            def toggle():
                """Toggle visibility of the data series and update UI accordingly."""
                # Flip line visibility
                visible = not line_obj.get_visible()
                line_obj.set_visible(visible)

                # Special handling for temperature line: also control high/low labels
                if line_obj == s.temp_line:
                    for label in s.temp_high_labels + s.temp_low_labels:
                        label.set_visible(visible)
                # Special handling for tide line: also control H/L labels
                elif hasattr(s, 'tide_line') and line_obj == s.tide_line:
                    for label in s.tide_labels:
                        label.set_visible(visible)
                    for scatter in s.tide_scatter:
                        scatter.set_visible(visible)
                # Special handling for humidity line: also control extrema labels
                elif line_obj == s.humi_line:
                    for label in s.humidity_labels:
                        label.set_visible(visible)
                # Special handling for wind line: also control extrema labels
                elif line_obj == s.wind_line:
                    for label in s.wind_labels:
                        label.set_visible(visible)
                # Special handling for pressure line: also control right y-axis
                elif hasattr(s, 'pressure_line') and line_obj == s.pressure_line:
                    if visible:
                        s.pressure_axis.set_ylabel('Barometric Pressure (hPa)', color=COL_PRESS, fontsize=9)
                        s.pressure_axis.tick_params(axis='y', labelcolor=COL_PRESS, labelsize=9, pad=18)
                        s.pressure_axis.spines['right'].set_visible(True)  # Show right axis spine
                    else:
                        s.pressure_axis.set_ylabel('')
                        s.pressure_axis.tick_params(axis='y', labelcolor='none')
                        s.pressure_axis.spines['right'].set_visible(False)  # Hide right axis spine
                    s.pressure_visible = visible  # Persist state
                
                # Persist dewpoint state
                if hasattr(s, 'dew_line') and line_obj == s.dew_line:
                    s.dew_visible = visible

                # Show a radio-like visual state while keeping button behavior.
                if visible:
                    btn.config(text='◉', fg='#1f7a1f')
                else:
                    btn.config(text='○', fg='#aaaaaa')

                s._recalc_ylim()
                s.canvas.draw()

            btn_text = '◉' if initial_visible else '○'
            btn_fg = '#1f7a1f' if initial_visible else '#aaaaaa'

            btn = tk.Button(
                row,
                text=btn_text,
                font=('Helvetica', 14),
                command=toggle,
                relief='flat',
                bg='#fff',
                activebackground='#fff',
                fg=btn_fg,
                activeforeground=btn_fg,
                borderwidth=0,
                highlightthickness=0,
                cursor='hand2',
                padx=0, pady=0
            )
            btn.pack(side='left', padx=(4, 0))

        # Populate legend with chart lines
        # Restore previous toggle states (if they were set)
        if hasattr(s, 'dew_visible') and s.dew_line:
            s.dew_line.set_visible(s.dew_visible)
        if hasattr(s, 'pressure_visible') and s.pressure_line:
            s.pressure_line.set_visible(s.pressure_visible)
        
        add_item('Temperature (°F)', COL_TEMP, '-', LW_TEMP, s.temp_line, initial_visible=True)
        add_item('Wind Speed (mph)', COL_WIND, '-', LW_WIND, s.wind_line, initial_visible=True)
        add_item('Humidity (%)', COL_HUMI, '--', LW_HUMI, s.humi_line, initial_visible=True)
        add_item('Dewpoint (°F)', COL_DEW, '-', LW_DEW, getattr(s, 'dew_line', None), initial_visible=getattr(s, 'dew_visible', False))
        add_item('Tide Height (in)', COL_TIDE, ':', LW_TIDE, getattr(s, 'tide_line', None), initial_visible=True)
        add_item('Barometric Pressure (hPa)', COL_PRESS, '-', LW_PRESS, getattr(s, 'pressure_line', None), initial_visible=getattr(s, 'pressure_visible', False))

        # Add explanatory text at bottom of legend
        tk.Label(wrapper, text='Fog, Rain, & Snow events are more likely if darker.',
                 font=('Helvetica', 9, 'italic'), bg='#fff', fg='#666',
                 wraplength=280, justify='left').pack(anchor='w', pady=(8, 0))


    # ============ WEATHER ICONS & MOON PHASES ============

    def _wx_icon(s, short_forecast):
        """Get weather icon emoji based on forecast text."""
        f=(short_forecast or '').lower()
        mp=[(('thunder','t-storm','tstorm','storms','thunderstorm'),'⛈'),
            (('snow','sleet','flurr','blizzard','ice'),'❄'),
            (('rain','showers','drizzle','sprinkl'),'🌧'),
            (('fog','mist','haze','smoke'),'🌫'),
            (('wind','breezy','gust'),'💨'),
            (('overcast','cloudy'),'☁'),
            (('partly','mostly sunny','mostly clear'),'⛅'),
            (('sunny','clear'),'☀')]
        for ks,v in mp:
            if any(k in f for k in ks): return v
        return '○'

    def _wx_icon_fallback(s, short_forecast):
        """Fallback weather icons without emoji fonts."""
        f=(short_forecast or '').lower()
        mp=[(('thunder','t-storm','tstorm','storms','thunderstorm'),'⚡'),
            (('snow','sleet','flurr','blizzard','ice'),'❄'),
            (('rain','showers','drizzle','sprinkl'),'☔'),
            (('fog','mist','haze','smoke'),'≋'),
            (('wind','breezy','gust'),'⇝'),
            (('overcast','cloudy'),'☁'),
            (('partly','mostly sunny','mostly clear'),'⛅'),
            (('sunny','clear'),'☀')]
        for ks,v in mp:
            if any(k in f for k in ks): return v
        return '○'

    def _find_period(s, periods, want_night):
        """Find day or night period from forecast data."""
        for per in periods:
            name = per.get('name','')
            is_night = ('Night' in name) or ('Tonight' in name)
            if want_night==is_night: return per
        return periods[0] if periods else None

    def _to_local_naive(s, iso_str):
        """Convert ISO timestamp to local naive datetime."""
        dt = datetime.fromisoformat(iso_str.replace('Z','+00:00'))
        local_tz = datetime.now().astimezone().tzinfo
        if dt.tzinfo is not None: dt = dt.astimezone(local_tz).replace(tzinfo=None)
        return dt

    def _moon_i(s, dt):
        """Calculate moon phase index (0-7)."""
        if dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
        else: dt=dt.astimezone(timezone.utc)
        y,m=dt.year, dt.month
        d=dt.day + (dt.hour + dt.minute/60 + dt.second/3600)/24
        if m<=2: y-=1; m+=12
        A=y//100; B=2-A+(A//4)
        jd=int(365.25*(y+4716)) + int(30.6001*(m+1)) + d + B - 1524.5
        sm=29.530588853; age=(jd-2451550.1)%sm
        return int((age/sm)*8 + 0.5)%8

    def _moon(s, dt):
        """Get moon phase emoji."""
        return ('🌑','🌒','🌓','🌔','🌕','🌖','🌗','🌘')[s._moon_i(dt)]

    def _moon_plot(s, dt):
        """Get moon phase for plotting (with fallback)."""
        return s._moon(dt) if s.ef is not None else ('○','◔','◑','◕','●','◕','◑','◔')[s._moon_i(dt)]

    def _pressure(s, hpa):
        """Convert pressure to display units."""
        if hpa is None: return None
        if str(s.pressure_unit).lower()=='inhg': return hpa*0.0295299830714
        return hpa

    def _pressure_label(s):
        """Get pressure axis label."""
        return 'Barometric Pressure (inHg)' if str(s.pressure_unit).lower()=='inhg' else 'Barometric Pressure (hPa)'

    def _format_pressure_display(s, value):
        """Format pressure value for display."""
        return f"{value:.2f} inHg" if str(s.pressure_unit).lower()=='inhg' else f"{value:.1f} hPa"

    # ============ PLOTTING ============

    def _plot(s, par, h, p, lat, lon):
        """
        Create the main weather data plot with all series and overlays.

        Args:
            par: Parent frame for the plot
            h: Hourly weather data
            p: NOAA forecast periods
            lat, lon: Coordinates for tide data
        """
        # Extract data series from hourly data
        t, te, hu, dp, wi, bp_list, wc = [], [], [], [], [], [], []
        for x in h:
            try:
                dt=s._to_local_naive(x['startTime']); t.append(dt)
                te.append(x['temperature'])
                v=x.get('relativeHumidity',{}).get('value'); hu.append(v if v is not None else None)
                d=x.get('dewpoint',{}).get('value'); dp.append(d*9/5+32 if d is not None else None)
                ws=x.get('windSpeed','0 mph')
                try: wi.append(int(ws.split()[0]))
                except Exception: wi.append(None)
                bp=x.get('barometricPressure',{}).get('value'); bp_list.append(s._pressure(bp) if bp is not None else None)
                wc.append(x.get('weatherCode'))
            except Exception: pass

        # Helper function to create time spans from boolean masks
        def spans_from_mask(times, mask):
            spans=[]; in_seg=False; seg_start=None
            for i,flag in enumerate(mask):
                if flag and not in_seg: in_seg=True; seg_start=times[i]
                if (not flag or i==len(mask)-1) and in_seg:
                    seg_end = (times[i] if not flag or i<len(mask)-1 else
                               times[i] + (times[-1]-times[-2] if len(times)>=2 else timedelta(hours=1)))
                    spans.append((seg_start, seg_end)); in_seg=False
            return spans

        # Build masks for weather conditions
        fog_mask=[]
        for i in range(len(t)):
            if te[i] is None or dp[i] is None or wi[i] is None:
                fog_mask.append(False); continue
            spread=abs(te[i]-dp[i]); wind_ok=wi[i]<=5
            fog_mask.append((spread<=4.0) and wind_ok)

        rain_codes=set(range(51,58)) | set(range(61,68)) | {80,81,82,95,96,99}
        snow_codes={71,72,73,74,75,77,85,86}
        rain_mask=[(wc[i] in rain_codes) if wc[i] is not None else False for i in range(len(t))]
        snow_mask=[(wc[i] in snow_codes) if wc[i] is not None else False for i in range(len(t))]
        clear_mask=[(wc[i]==0) if wc[i] is not None else False for i in range(len(t))]

        # Create time spans for weather overlays
        fog_spans  = spans_from_mask(t, fog_mask)
        rain_spans = spans_from_mask(t, rain_mask)
        snow_spans = spans_from_mask(t, snow_mask)
        clear_spans= spans_from_mask(t, clear_mask)

        # Day helpers
        day_list = sorted({dt.date() for dt in t})
        hours_by_day = {day: [i for i,dtv in enumerate(t) if dtv.date()==day] for day in day_list}

        def _percent(mask, day):
            """Calculate percentage of hours with condition for a day."""
            idxs = hours_by_day.get(day, [])
            if not idxs: return None
            n_yes = sum(1 for i in idxs if mask[i])
            return int(round(100 * n_yes / max(1,len(idxs))))

        def _pop_from_noaa(periods, day):
            """Get precipitation probability from NOAA forecast."""
            vals=[]
            for per in periods:
                try:
                    st=s._to_local_naive(per['startTime']).date()
                    if st!=day: continue
                    v=per.get('probabilityOfPrecipitation',{}).get('value')
                    if isinstance(v,(int,float)) and v is not None: vals.append(v)
                except Exception: continue
            return int(round(max(vals))) if vals else None

        def _periods_for_day(periods, day):
            """Get all forecast periods for a specific day."""
            out=[]
            for per in periods:
                try:
                    st=s._to_local_naive(per['startTime']).date()
                    if st==day: out.append(per)
                except Exception: continue
            return out

        # Per-day chances (for shading)
        rain_chance = {}
        snow_chance = {}
        fog_chance  = {}
        for day in day_list:
            rain_pct = _percent(rain_mask, day)
            snow_pct = _percent(snow_mask, day)
            fog_pct = _percent(fog_mask, day)

            rc = _pop_from_noaa(p, day)
            if rc is None:
                # If event is present but no prob % from API, assume 50% chance for shading
                rain_chance[day] = 50 if rain_pct > 0 else 0
            else:
                rain_chance[day] = rc if isinstance(rc, int) else (50 if rain_pct > 0 else 0)

            snow_chance[day] = snow_pct if snow_pct > 0 else 0
            fog_chance[day] = fog_pct if fog_pct > 0 else 0

            # If there is no numeric chance but there is a detected event, use 50 by default
            if snow_chance[day] == 0 and snow_pct > 0:
                snow_chance[day] = 50
            if fog_chance[day] == 0 and fog_pct > 0:
                fog_chance[day] = 50

        # Text/Code-based severity
        def _severity_from_text_and_codes(day_periods, day, kind):
            """Determine severity text from forecast periods."""
            text = ' '.join([(per.get('shortForecast') or '') for per in day_periods]).lower()
            if kind=='fog':
                # We won't display fog severity in the top label; still return something reasonable if needed elsewhere
                if 'dense' in text and 'fog' in text: return 'Dense Fog'
                if 'patchy' in text and 'fog' in text: return 'Patchy Fog'
                return 'Fog'
            if kind=='rain':
                if 'thunder' in text: return 'T-storms'
                if 'heavy' in text and 'rain' in text: return 'Hvy Rain'
                if 'moderate' in text and 'rain' in text: return 'Mod Rain'
                if any(k in text for k in ('drizzle','sprinkle','light rain')): return 'Lt Rain'
                return 'Rain'
            if kind=='snow':
                if 'blizzard' in text: return 'Blizzard'
                if 'heavy' in text and 'snow' in text: return 'Hvy Snow'
                if 'moderate' in text and 'snow' in text: return 'Mod Snow'
                if any(k in text for k in ('flurr','light snow','sleet')): return 'Lt Snow'
                return 'Snow'
            return ''

        # Clear never overlaps precip/fog
        def _overlaps(a,b): (as_,ae)=a; (bs,be)=b; return not (ae<=bs or be<=as_)
        def _subtract_overlaps(base_spans, blockers):
            out=[]
            for as_,ae in base_spans:
                cur_st,cur_en=as_,ae
                for bs,be in blockers:
                    if not _overlaps((cur_st,cur_en),(bs,be)): continue
                    if bs<=cur_st and be>=cur_en: cur_st,cur_en=None,None; break
                    if bs<=cur_st<be<cur_en: cur_st=be
                    elif cur_st<bs<cur_en<=be: cur_en=bs
                    elif cur_st<bs and be<cur_en: out.append((cur_st,bs)); cur_st=be
                if cur_st is not None and cur_st<cur_en: out.append((cur_st,cur_en))
            return out
        clear_spans=_subtract_overlaps(clear_spans, fog_spans+rain_spans+snow_spans)

        # === Plot Setup ===
        fig=Figure(figsize=(12.2, 6.3), facecolor='#fff')
        ax = fig.add_subplot(111, facecolor='#fff')
        
        # Create secondary axis early (used for pressure line)
        ax2 = ax.twinx()
        s.pressure_axis = ax2  # Store reference for toggling

        # Helper: alpha from day's chance (now 0.95 scale +0.05)
        def _alpha_for(kind, start_dt):
            day = start_dt.date()
            pct = {'rain': rain_chance.get(day,0), 'snow': snow_chance.get(day,0), 'fog': fog_chance.get(day,0)}.get(kind,0)
            return (max(0,min(100,int(pct))) / 100.0) * 0.85 +0.10

        # Spans with variable alpha
        for start,end in fog_spans:
            ax.axvspan(start, end,
                       facecolor=s._rgba_with_alpha(FOG_FACE_RGBA, _alpha_for('fog', start)),
                       linewidth=0.0, zorder=0)
        for start,end in rain_spans:
            ax.axvspan(start, end,
                       facecolor=s._rgba_with_alpha(RAIN_FACE_RGBA, _alpha_for('rain', start)),
                       edgecolor=RAIN_EDGE_RGBA, hatch=RAIN_HATCH, linewidth=0.35, zorder=0)
        for start,end in snow_spans:
            ax.axvspan(start, end,
                       facecolor=s._rgba_with_alpha(SNOW_FACE_RGBA, _alpha_for('snow', start)),
                       edgecolor=SNOW_EDGE_RGBA, hatch=SNOW_HATCH, linewidth=0.35, zorder=0)



        # --- compute tide_series BEFORE any plotting uses it ---

        tide_series = None
        try:
            if t:
                station_id = s._nearest_tide_station(lat, lon)
                start = datetime(t[0].year, t[0].month, t[0].day, t[0].hour)
                end   = datetime(t[-1].year, t[-1].month, t[-1].day, t[-1].hour)
                tide_map = s._tide_predictions_map(station_id, start, end)
                if tide_map:
                    tide_series = [
                        tide_map.get(datetime(dt.year, dt.month, dt.day, dt.hour))
                        for dt in t
                    ]
        except Exception:
            tide_series = None

        # --- Main data series (checkbox-ready) ---

        # Temperature line
        s.temp_line, = ax.plot(t, te, color=COL_TEMP, linewidth=LW_TEMP, zorder=3)

        # Initialize lists to store high/low text labels
        s.temp_high_labels = []
        s.temp_low_labels = []
        s.tide_labels = []
        s.tide_scatter = []
        s.humidity_labels = []
        s.wind_labels = []

        # Wind line
        s.wind_line, = ax.plot(
            t, wi, color=COL_WIND, linewidth=LW_WIND,
            linestyle='-', alpha=0.7, zorder=1
        )

        # Humidity line
        s.humi_line, = ax.plot(
            t, hu, color=COL_HUMI, linewidth=LW_HUMI,
            linestyle='--', alpha=0.7, zorder=1
        )

        # Dewpoint line
        if any(v is not None for v in dp):
            s.dew_line, = ax.plot(
                t, dp, color=COL_DEW, linewidth=LW_DEW, zorder=3
            )
            s.dew_line.set_visible(False)  # Default OFF
        else:
            s.dew_line = None

        # Tide line (now safe because tide_series exists)
        if tide_series and any(v is not None for v in tide_series):
            s.tide_line, = ax.plot(
                t, tide_series,
                color=COL_TIDE, linewidth=LW_TIDE,
                linestyle=':', zorder=2
            )
        else:
            s.tide_line = None

        # Pressure line
        if any(v is not None for v in bp_list):
            s.pressure_line, = ax2.plot(
                t,
                [s._pressure(v) for v in bp_list],
                color=COL_PRESS, linewidth=LW_PRESS,
                linestyle='-', zorder=3
            )
            s.pressure_line.set_visible(False)  # Default OFF
        else:
            s.pressure_line = None

        # --- Tide H/L markers (AFTER main tide plot) ---

        if tide_series and any(v is not None for v in tide_series):
            valid = [(i,v) for i,v in enumerate(tide_series) if v is not None]
            if valid:
                i_max = max(valid, key=lambda kv: kv[1])[0]
                i_min = min(valid, key=lambda kv: kv[1])[0]
                for i, tag in [(i_max,'H'), (i_min,'L')]:
                    x, y = t[i], tide_series[i]
                    scatter_point = ax.scatter([x], [y], s=12, color=COL_DEW, alpha=0.7,
                                   edgecolor='none', zorder=4)
                    s.tide_scatter.append(scatter_point)
                    tide_label = ax.text(
                        x, y+0.5, f"{tag} {y:.0f}\"",
                        fontsize=9, ha='center', va='bottom',
                        color=COL_DEW, zorder=5,
                        bbox=s._label_back(COL_DEW, pad=0.18)
                    )
                    s.tide_labels.append(tide_label)


        # Pressure axis (already plotted above as s.pressure_line)
        if any(v is not None for v in bp_list):
            # Pressure data exists, but show axis only if pressure line is visible
            if s.pressure_line.get_visible():
                s.pressure_axis.set_ylabel('Barometric Pressure (hPa)', color=COL_PRESS, fontsize=9)
                s.pressure_axis.tick_params(axis='y', labelcolor=COL_PRESS, labelsize=9, pad=18)
                s.pressure_axis.spines['right'].set_visible(True)
            else:
                # Pressure off by default - hide axis
                s.pressure_axis.set_ylabel('')
                s.pressure_axis.tick_params(axis='y', labelcolor='none')
                s.pressure_axis.spines['right'].set_visible(False)
        else:
            # No pressure data - hide axis
            s.pressure_axis.set_ylabel('')
            s.pressure_axis.tick_params(axis='y', labelcolor='none')
            s.pressure_axis.spines['right'].set_visible(False)

        # Cosmetics
        if t:
            start_xlim=datetime(t[0].year,t[0].month,t[0].day)
            end_xlim  =datetime(t[-1].year,t[-1].month,t[-1].day)+timedelta(days=1)
            ax.set_xlim(start_xlim, end_xlim)
        ax.set_title(f"{len(sorted({dt.date() for dt in t}))}-Day Weather Forecast", fontsize=13, color='#333', loc='left', pad=10, fontweight='normal')
        ax.grid(True, alpha=0.9, color='#ccc', linestyle='-', linewidth=0.7, zorder=0)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
        ax.xaxis.set_major_locator(mdates.DayLocator())
        ax.set_xlabel('Date', fontsize=9, color='#666')
        ax.tick_params(colors='#666', labelsize=9, length=0)
        for sp in ax.spines.values(): sp.set_visible(False)
        ax.margins(y=0.12)

        # HUMIDITY extrema labels
        hv=[(i,v) for i,v in enumerate(hu) if v is not None]
        if hv:
            i_hmax=max(hv, key=lambda kv: kv[1])[0]; i_hmin=min(hv, key=lambda kv: kv[1])[0]
            for i_idx in (i_hmax,i_hmin):
                xh,yh=t[i_idx],hu[i_idx]
                offs = -1.0 if i_idx==i_hmin else +1.0
                va = 'top' if i_idx==i_hmin else 'bottom'
                humidity_label = ax.text(xh, (yh if yh is not None else 0)+offs, f"{int(round(yh))}%",
                        fontsize=9, ha='center', va=va, color=COL_HUMI, zorder=5,
                        bbox=s._label_back(COL_HUMI, pad=0.18))
                s.humidity_labels.append(humidity_label)

        # WIND extrema labels
        wv=[(i,v) for i,v in enumerate(wi) if v is not None]
        if wv:
            i_wmax=max(wv, key=lambda kv: kv[1])[0]; i_wmin=min(wv, key=lambda kv: kv[1])[0]
            for i_idx in (i_wmax,i_wmin):
                xw,yw=t[i_idx], wi[i_idx]
                offs = -1.0 if i_idx==i_wmin else +1.0
                va = 'top' if i_idx==i_wmin else 'bottom'
                wind_label = ax.text(xw, (yw if yw is not None else 0)+offs, f"{int(round(yw))} mph",
                        fontsize=9, ha='center', va=va, color=COL_WIND, zorder=5,
                        bbox=s._label_back(COL_WIND, pad=0.18))
                s.wind_labels.append(wind_label)
        
        # === Daily icons + high/low ===
        if t and te:

            y0, y1 = ax.get_ylim()
            y_range = y1 - y0
            extra = max(ICON_ABS_PAD_F, y_range * ICON_FRAC_PAD)

            # Helper: choose the period used for the daily forecast icon
            def _period_for_date(periods, day):
                day_per, any_per = None, None
                for per in periods:
                    try:
                        st = s._to_local_naive(per['startTime']).date()
                    except Exception:
                        continue
                    if st == day:
                        name = per.get('name', '')
                        if ('Night' not in name) and ('Tonight' not in name) and day_per is None:
                            day_per = per
                        if any_per is None:
                            any_per = per
                return day_per or any_per

            # Loop through each forecasting day
            for day in sorted({dt.date() for dt in t}):

                # Get hourly indexes belonging to this day
                idxs = [i for i, dtv in enumerate(t) if dtv.date() == day and te[i] is not None]
                if not idxs:
                    continue

                # Pick the forecast period so we know which icon to draw
                per = _period_for_date(p, day)
                sf = per.get('shortForecast', '') if per else ''
                icon = s._wx_icon(sf) if s.ef is not None else s._wx_icon_fallback(sf)

                # --- Find the index closest to NOON ---
                noon_target = datetime(day.year, day.month, day.day, 12, 0)
                noon_idx = min(idxs, key=lambda i: abs((t[i] - noon_target).total_seconds()))

                # Noon coordinates
                x_noon, y_noon = t[noon_idx], te[noon_idx]

                # High/low temps (only show if temp line is visible)
                if s.temp_line.get_visible():
                    imax = max(idxs, key=lambda i: te[i])
                    imin = min(idxs, key=lambda i: te[i])

                    # High temp label
                    x_max, y_max = t[imax], te[imax]
                    high_label = ax.text(
                        x_max,
                        y_max + LABEL_ABS_PAD_F,
                        f"{y_max}°F",
                        fontsize=9,
                        ha='center',
                        va='bottom',
                        color='#333',
                        zorder=6,
                        bbox=dict(boxstyle='round,pad=0.16', facecolor=(1,1,1,0.10), edgecolor='none')
                    )
                    s.temp_high_labels.append(high_label)

                    # Low temp label
                    x_min, y_min = t[imin], te[imin]
                    low_label = ax.text(
                        x_min,
                        y_min - LABEL_ABS_PAD_F,
                        f"{y_min}°F",
                        fontsize=9,
                        ha='center',
                        va='top',
                        color='#333',
                        zorder=6,
                        bbox=dict(boxstyle='round,pad=0.16', facecolor=(1,1,1,0.10), edgecolor='none')
                    )
                    s.temp_low_labels.append(low_label)
                    
                    # --- Position the icon with collision detection ---
                    y_icon = y_noon + LABEL_ABS_PAD_F + extra
                    x_icon = x_noon
                    
                    # Collision detection: shift icon if too close to high/low temperature labels
                    collision_threshold = 0.6  # days (at least 0.6 days, ~14-15 hours apart)
                    if imax != noon_idx and abs((t[imax] - t[noon_idx]).total_seconds()) / 86400.0 < collision_threshold:
                        y_icon = y_icon - (y_range * 0.08)  # Move icon down instead of left to avoid temp label collision
                    if imin != noon_idx and abs((t[imin] - t[noon_idx]).total_seconds()) / 86400.0 < collision_threshold:
                        y_icon = y_icon - (y_range * 0.08)  # Move down to avoid low temp label collision

                    if s.ef is not None:
                        ax.text(
                            x_icon,
                            y_icon,
                            icon,
                            fontsize=16,
                            ha='center',
                            va='bottom',
                            zorder=7,
                            fontproperties=s.ef
                        )
                    else:
                        ax.text(
                            x_icon,
                            y_icon,
                            icon,
                            fontsize=16,
                            ha='center',
                            va='bottom',
                            zorder=7
                        )
                else:
                    # If temp line not visible, just draw icon at default position
                    y_icon = y_noon + LABEL_ABS_PAD_F + extra
                    if s.ef is not None:
                        ax.text(
                            x_noon,
                            y_icon,
                            icon,
                            fontsize=16,
                            ha='center',
                            va='bottom',
                            zorder=7,
                            fontproperties=s.ef
                        )
                    else:
                        ax.text(
                            x_noon,
                            y_icon,
                            icon,
                            fontsize=16,
                            ha='center',
                            va='bottom',
                            zorder=7
                        )

        # ---- Top inline labels with collision avoidance (severity-only) ----
        def _first_start_on_day(spans, day):
            """Get the first start time for spans on a given day."""
            if not spans: return None
            starts=sorted([st for (st,ed) in spans if isinstance(st,datetime) and st.date()==day])
            return starts[0] if starts else None

        LINE_STEP=0.035
        for day in day_list:
            pday = [per for per in p if s._to_local_naive(per['startTime']).date()==day]
            rain_first = _first_start_on_day(rain_spans, day)
            snow_first = _first_start_on_day(snow_spans, day)
            fog_first  = _first_start_on_day(fog_spans, day)

            def sev(kind): return _severity_from_text_and_codes(pday, day, kind)

            labels=[]
            if rain_first is not None: labels.append((rain_first, sev('rain'), (0,0,0,0.70), (0.62,0.62,0.62,0.42)))
            if snow_first is not None: labels.append((snow_first, sev('snow'), (1,1,1,0.95), (0.22,0.22,0.22,0.60)))
            if fog_first  is not None: labels.append((fog_first,  "Fog", (1,1,1,0.92), (0.18,0.18,0.18,0.60)))

            items=[it for it in labels if it[0] is not None]; items.sort(key=lambda it: it[0])
            placed=[]  # store (time, row)
            row_spans={0:[],1:[],2:[]}
            def _is_active(dt, spans):
                return any(start <= dt <= end for start, end in spans)
            def _span_for_label(txt):
                tlt=txt.lower()
                if 'fog' in tlt:
                    return fog_spans
                if 'snow' in tlt:
                    return snow_spans
                if 'rain' in tlt or 't-storm' in tlt or 'tstorm' in tlt:
                    return rain_spans
                return []

            for x_dt, txt, txt_rgba, bg_rgba in items:
                active_rows = (
                    int(_is_active(x_dt, rain_spans)) +
                    int(_is_active(x_dt, snow_spans)) +
                    int(_is_active(x_dt, fog_spans))
                )
                start_row = min(active_rows, 2)
                max_rows = 3

                # Choose topmost available row (0 is top) by conflict + event activity
                chosen_row = None
                for candidate in range(0, max_rows):
                    # If row has an active event at this time, skip
                    if any(start <= x_dt <= end for start,end in row_spans[candidate]):
                        continue
                    # Check no label conflict in row
                    conflict = any(
                        prow == candidate and abs((x_dt - px).total_seconds()) / 3600.0 < 3.0
                        for px, prow in placed
                    )
                    if not conflict:
                        chosen_row = candidate
                        break

                if chosen_row is None:
                    # No free row; fallback to start_row or lowest available
                    chosen_row = start_row
                    if chosen_row >= max_rows:
                        chosen_row = max_rows - 1

                row = chosen_row

                y_line = INLINE_Y - (row * LINE_STEP)

                ax.text(x_dt, y_line, txt, transform=ax.get_xaxis_transform(),
                        va='top', ha='left', fontsize=9, color=txt_rgba, zorder=8,
                        bbox=dict(boxstyle='round,pad=0.24', facecolor=bg_rgba, edgecolor='none'))
                placed.append((x_dt, row))

                # Record span to keep occupancy accurate
                for span in _span_for_label(txt):
                    if span[0] <= x_dt <= span[1]:
                        row_spans[row].append(span)

        # Moon strip
        for day in day_list:
            x_moon=datetime(day.year,day.month,day.day,21,0,0)
            moon_text=s._moon_plot(x_moon)
            if s.ef is not None:
                ax.text(x_moon, MOON_STRIP_Y, moon_text, transform=ax.get_xaxis_transform(),
                        clip_on=False, fontsize=22, ha='center', va='bottom', zorder=6, fontproperties=s.ef)
            else:
                ax.text(x_moon, MOON_STRIP_Y, moon_text, transform=ax.get_xaxis_transform(),
                        clip_on=False, fontsize=22, ha='center', va='bottom', zorder=6)

        # Tighter sides; a bit lower bottom; keep top for title
        fig.subplots_adjust(top=0.86, left=0.042, right=0.940, bottom=0.095)  # right margin pulled in slightly
        c=FigureCanvasTkAgg(fig, master=par); c.draw(); c.get_tk_widget().pack(fill='both', expand=True)
        
        # Save canvas for redraw (used by legend toggle buttons)
        s.canvas = c

        # Store data for ylim recalculation
        s.data_te = te
        s.data_hu = hu
        s.data_dp = dp
        s.data_wi = wi
        s.data_tide = tide_series

    def _recalc_ylim(s):
        """
        Recalculate y-axis limits based on currently visible series.
        This ensures the plot uses available space when series are toggled off.
        """
        if not hasattr(s, 'canvas') or s.canvas is None:
            return
        
        ax = s.canvas.figure.axes[0]  # Main axis
        
        # Collect all data from visible lines
        all_values = []
        
        if hasattr(s, 'temp_line') and s.temp_line.get_visible() and s.data_te:
            all_values.extend([v for v in s.data_te if v is not None])
        
        if hasattr(s, 'humi_line') and s.humi_line.get_visible() and s.data_hu:
            all_values.extend([v for v in s.data_hu if v is not None])
        
        if hasattr(s, 'dew_line') and s.dew_line and s.dew_line.get_visible() and s.data_dp:
            all_values.extend([v for v in s.data_dp if v is not None])
        
        if hasattr(s, 'wind_line') and s.wind_line.get_visible() and s.data_wi:
            all_values.extend([v for v in s.data_wi if v is not None])
        
        if hasattr(s, 'tide_line') and s.tide_line and s.tide_line.get_visible() and s.data_tide:
            all_values.extend([v for v in s.data_tide if v is not None])
        
        if all_values:
            y_min = min(all_values)
            y_max = max(all_values)
            y_range = y_max - y_min
            margin = max(0.12 * y_range, 1.0)  # At least 12% margin or 1 unit
            ax.set_ylim(y_min - margin, y_max + margin)
        else:
            # If no data, reset to default
            ax.margins(y=0.12)

    # ============ TIDES ============

    def _haversine(s, lat1, lon1, lat2, lon2):
        """Calculate distance between two points using haversine formula."""
        R=6371.0; phi1,phi2=math.radians(lat1), math.radians(lat2)
        dphi=math.radians(lat2-lat1); dl=math.radians(lon2-lon1)
        a=math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dl/2)**2
        return 2*R*math.asin(math.sqrt(a))

    def _nearest_tide_station(s, lat, lon):
        """
        Find the nearest NOAA tide station to the given coordinates.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            Station ID string or None
        """
        COASTAL_MAX_KM = 97  # >60 miles

        urls = [
            "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=predictions",
            "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json"
        ]

        best_id = None
        best_dist = None

        for url in urls:
            try:
                resp = requests.get(url, timeout=10)
                if resp.status_code != 200:
                    continue

                js = resp.json()
                stations = js.get("stations", [])

                for st in stations:
                    slat, slon = st.get("lat"), st.get("lng")
                    sid = st.get("id")

                    if slat is None or slon is None or not sid:
                        continue

                    d = s._haversine(lat, lon, slat, slon)

                    # Must be close to coastline
                    if d > COASTAL_MAX_KM:
                        continue

                    if best_dist is None or d < best_dist:
                        best_dist = d
                        best_id = sid

            except Exception:
                continue

        return best_id

    def _tide_predictions_map(s, station_id, start_dt, end_dt):
        """
        Fetch tide predictions for a station and time range.

        Args:
            station_id: NOAA station ID
            start_dt: Start datetime
            end_dt: End datetime

        Returns:
            Dict mapping datetime to tide height in inches
        """
        if not station_id: return {}
        url = 'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter'
        params = {
            'product': 'predictions',
            'application': 'RMAC Weather',
            'begin_date': start_dt.strftime('%Y%m%d %H:%M'),
            'end_date': end_dt.strftime('%Y%m%d %H:%M'),
            'datum': 'MLLW',
            'station': station_id,
            'time_zone': 'lst_ldt',
            'units': 'english',
            'interval': 'h',
            'format': 'json',
        }
        try:
            r = requests.get(url, params=params, timeout=12)
            if r.status_code != 200: return {}
            js = r.json(); data = js.get('predictions', [])
            if not isinstance(data, list): return {}
            out = {}
            for p in data:
                t_str, v_str = p.get('t') , p.get('v')
                if not t_str or v_str is None: continue
                try:
                    dt = datetime.strptime(t_str, '%Y-%m-%d %H:%M'); inches = float(v_str) * 12.0
                except Exception: continue
                out[dt] = inches
            return out
        except Exception:
            return {}

if __name__=='__main__':
    """
    Main entry point for the weather application.
    Initializes and runs the Tkinter GUI.
    """
    try:
        r=tk.Tk(); WeatherApp(r); r.mainloop()
    except Exception as e:
        print(f'Error: {e}')
        import traceback; traceback.print_exc()
        input('Press Enter to close...')
