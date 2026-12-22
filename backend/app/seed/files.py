"""What the sample files say. Every person, organisation and number here is made up.

Each past event has one entry. `missing` names the file types left out on purpose, and
`scanned` names those saved as a picture of a page, to try OCR.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Speaker:
    name: str
    designation: str
    organisation: str
    type: str
    about: str


@dataclass(frozen=True)
class SampleFiles:
    purpose: str
    participants: int
    held: str
    feedback: str
    speakers: list[Speaker] = field(default_factory=list)
    missing: str = ""
    scanned: str = ""
    unconfirmed: bool = False


# One event to a few lines keeps this list easy to scan.
# fmt: off
S = Speaker
F = SampleFiles

FILES = {
    "Web Development Bootcamp": F(
        "to teach second-year students to build and publish a small website", 64,
        "Students worked in pairs and published 32 websites by the end of the second day.",
        "Most students wanted a follow-up on databases and sign-in pages.",
        [S("Naren Vasudevan", "Senior Web Developer", "Palmleaf Software", "industry",
           "He has built online shops and booking sites for eleven years.")]),
    "Study Skills Seminar for First Years": F(
        "to help first-year students plan their study time and prepare for tests", 180,
        "The speaker showed how to plan a week and how to take useful notes.",
        "Students asked for a printed weekly planner.",
        [S("Dr. Usha Pillai", "Student Counsellor", "Hill View Guidance Centre", "other",
           "She has guided school and college students for sixteen years.")]),
    "Network Fundamentals Workshop": F(
        "to give hands-on practice in cabling, addressing and simple routing", 48,
        "Each team wired a small office network and connected it to a router.",
        "Students asked for more time with real routers.",
        [S("Farook Rahman", "Network Engineer", "Bluewire Networks", "industry",
           "He looks after office networks in four cities.")], missing="attendance"),
    "Solar Power Design Seminar": F(
        "to explain how a rooftop solar system is sized and costed", 92,
        "The speaker worked through the design of a 10 kilowatt rooftop system.",
        "Students asked for a visit to a working solar plant.",
        [S("Er. Malathi Sundar", "Assistant Engineer", "District Energy Office", "government",
           "She approves rooftop solar applications for the district.")], scanned="circular"),
    "Smart Campus Hackathon": F(
        "to build working ideas that save water, power or time on the campus", 126,
        "Twenty-eight teams took part. A water tank alarm won first prize.",
        "Teams asked for a longer testing period and better Wi-Fi.",
        [S("Rekha Balaji", "Product Manager", "Brightpath Labs", "industry",
           "She judged the final round and mentored six teams."),
         S("Dr. Anand Murthy", "Professor", "Riverside Institute of Technology", "academic",
           "He leads a research group on sensors and smart buildings.")]),
    "Python for Data Analysis": F(
        "to introduce tables, charts and simple statistics in Python", 58,
        "Students studied three years of rainfall data and drew their own charts.",
        "Students asked for a longer session with their own project data.",
        [S("Dr. Leela Krishnan", "Associate Professor", "Lakeside University", "academic",
           "She teaches statistics and has written two lab manuals.")], scanned="report"),
    "Blood Donation Camp": F(
        "to collect blood for the government hospital and raise awareness", 143,
        "The camp collected 118 units of blood. Doctors checked every donor first.",
        "Donors asked for the camp to be held twice a year.", missing="report"),
    "Cloud Careers Talk": F(
        "to explain the jobs, skills and certificates in cloud computing", 110,
        "The speaker described a working day in a cloud support team.",
        "Students asked for help in choosing a first certificate.",
        [S("Asha Menon", "Cloud Architect", "Example Cloud Ltd", "industry",
           "She designs cloud systems for banks and hospitals.")], scanned="profile"),
    "Cloud Skills Workshop": F(
        "to give practice in storage, virtual machines and access rules", 72,
        "Every student set up a virtual machine and a storage bucket.",
        "Students asked for a longer session, because the last exercise was rushed.",
        [S("Asha Menon", "Cloud Architect", "Example Cloud Ltd", "industry",
           "She designs cloud systems for banks and hospitals."),
         S("Vivek Anand", "Solutions Engineer", "Example Cloud Ltd", "industry",
           "He trains new cloud engineers.")]),
    "Internet of Things Seminar": F(
        "to show how sensors, networks and dashboards work together", 85,
        "The speaker showed a live dashboard of soil sensors on a farm.",
        "Students asked for sensor kits that they could borrow.", missing="profile"),
    "Women in Engineering Meet": F(
        "to connect women students with engineers from different fields", 156,
        "Three groups discussed first jobs, higher studies and returning to work.",
        "Students asked for a mentoring programme that lasts all year.",
        [S("Kamala Devi", "Joint Director", "State Skills Mission", "government",
           "She runs training centres in nine districts."),
         S("Shalini Iyer", "Founder", "Second Start Foundation", "other",
           "Her foundation helps women return to work.")]),
    "Technical Symposium 2026": F(
        "to bring students from many colleges together to compete and share ideas", 412,
        "Students from 23 colleges took part in nine contests.",
        "Visitors asked for clearer signs between the halls.", scanned="attendance"),
    "Database Design with Oracle": F(
        "to teach table design, keys and queries with a library example", 54,
        "Students designed the tables for a college library and wrote twenty queries.",
        "Students asked for practice questions on joins.",
        [S("Dr. Mohan Raj", "Professor", "Lakeside University", "academic",
           "He has taught databases for twenty years.")], missing="circular"),
    "Lean Manufacturing Guest Lecture": F(
        "to explain how factories cut waste and waiting time", 76,
        "The speaker showed how one factory cut its waiting time from nine days to three.",
        "Students asked for a visit to the factory.",
        [S("Prabhu Shankar", "Plant Manager", "Kaveri Auto Parts", "industry",
           "He manages a factory with 240 workers.")], unconfirmed=True),
    "Cloud Foundations Bootcamp": F(
        "to prepare students for a first cloud certificate", 68,
        "Students finished six labs and one practice test. The average score was 74.",
        "Students asked for a second practice test.",
        [S("Vivek Anand", "Solutions Engineer", "Example Cloud Ltd", "industry",
           "He trains new cloud engineers.")]),
    "Project Expo 2026": F(
        "to show final-year projects to industry visitors and junior students", 230,
        "Fifty-four projects were shown. A low-cost seed planter won first prize.",
        "Visitors asked for a booklet that lists every project.", missing="attendance, report"),
    "Robotics Hands-on Workshop": F(
        "to build and program a line-following robot", 45,
        "Fifteen teams built robots, and eleven finished the course without help.",
        "Students asked for a second workshop on robot arms.",
        [S("Dr. Sanjay Prakash", "Scientist", "National Robotics Laboratory", "government",
           "He works on robots that inspect bridges and pipes.")], scanned="report"),
    "Visit to Mettur Thermal Power Station": F(
        "to see how a power station works, from coal handling to the control room", 52,
        "Students saw the turbine hall and the control room in two groups.",
        "Students asked for more time in the control room.", scanned="circular"),
    "Research Paper Writing FDP": F(
        "to help faculty plan, write and submit a research paper", 38,
        "Each participant finished a first draft and reviewed another person's draft.",
        "Participants asked for a session on answering reviewers.",
        [S("Dr. Hema Chandran", "Dean of Research", "Riverside Institute of Technology",
           "academic", "She has edited two journals and reviewed over 300 papers."),
         S("Joel Mathew", "Science Editor", "Plain Pages Editing Service", "other",
           "He helps researchers write clearly.")]),
    "Bridge Design Contest": F(
        "to design and test model bridges made of wood", 60,
        "Twenty teams took part. The strongest bridge held 87 kilograms.",
        "Students asked for the marks to be explained in more detail."),
    "Generative AI for Engineers": F(
        "to show how engineers can use AI tools safely and check their answers", 95,
        "Students compared the answers of three AI tools and found mistakes in each.",
        "Students asked for clear rules on using AI in assignments.",
        [S("Nikhil Varma", "Machine Learning Engineer", "Brightpath Labs", "industry",
           "He builds tools that read medical forms.")], missing="attendance, report"),
    "Embedded Systems Winter School": F(
        "to give three days of practice with sensors, timers and displays", 0, "", ""),
}
