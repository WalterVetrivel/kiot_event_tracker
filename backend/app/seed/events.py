"""Sample events from July 2025 to June 2027.

The first department hosts the event, and the first person in the team is the in-charge.
Dates are fixed, so every reset gives the same events. They were chosen around
22 December 2026: earlier events are past and later ones are upcoming.
"""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class SampleEvent:
    title: str
    start: str
    days: int
    category: str | None
    departments: str
    clubs: str = ""
    venue: str | None = None
    team: str = ""
    added_by: str = ""  # The host HOD when empty
    state: str = "approved"
    reason: str | None = None

    @property
    def start_date(self) -> date:
        return date.fromisoformat(self.start)


# One event to a few lines keeps this list easy to scan.
# fmt: off
E = SampleEvent

PAST = [
    E("Web Development Bootcamp", "2025-07-18", 2, "Workshop", "CSE, IT",
      "Web and Mobile App Club", "Computer Lab 3", "Karthik Subramani, Divya Natarajan"),
    E("Study Skills Seminar for First Years", "2025-08-08", 1, "Seminar", "CSBS",
      "", "Main Auditorium", "Swathi Raman, Joseph Antony"),
    E("Network Fundamentals Workshop", "2025-08-22", 2, "Workshop", "IT",
      "CISCO Networking Academy", "Networking Lab", "Suresh Babu, Gayathri Mani"),
    E("Solar Power Design Seminar", "2025-09-12", 1, "Seminar", "EEE",
      "ISTE", "Seminar Hall 2", "Anitha Selvam"),
    E("Smart Campus Hackathon", "2025-10-10", 2, "Hackathon", "CSE, AI&DS, ECX",
      "SCINTEL, IEEE Computer Society", "Innovation Lab",
      "Arun Prakash, Ashwin Kumar, Nithya Balan"),
    E("Python for Data Analysis", "2025-11-14", 1, "Workshop", "AI&DS, CSE",
      "", "Computer Lab 1", "Priya Dharshini, Karthik Subramani"),
    E("Blood Donation Camp", "2025-12-05", 1, "Outreach", "Civil",
      "Synergy Squad", "Seminar Hall 1", "Hari Prasad, Vignesh Raja"),
    E("Cloud Careers Talk", "2026-01-23", 1, "Guest lecture", "CSE",
      "KIOT AWS Academy", "Seminar Hall 2", "Karthik Subramani"),
    E("Cloud Skills Workshop", "2026-02-18", 2, "Workshop", "CSE, IT",
      "KIOT AWS Academy", "Computer Lab 3", "Divya Natarajan, Suresh Babu"),
    E("Internet of Things Seminar", "2026-02-27", 1, "Seminar", "ECX, ECE",
      "IEEE Computer Society", "Seminar Hall 1", "Rahul Srinivas, Deepak Rajan"),
    E("Women in Engineering Meet", "2026-03-09", 1, "Seminar", "ECE, CSE",
      "ISTE", "Main Auditorium", "Kavitha Murugan, Divya Natarajan"),
    E("Technical Symposium 2026", "2026-03-27", 2, "Competition", "CSE, IT, ECE",
      "SCINTEL, ISTE", "Main Auditorium", "Arun Prakash, Gayathri Mani, Kavitha Murugan"),
    E("Database Design with Oracle", "2026-04-10", 2, "Workshop", "IT, CSBS",
      "Oracle Academy", "Computer Lab 2", "Gayathri Mani, Joseph Antony"),
    E("Lean Manufacturing Guest Lecture", "2026-04-24", 1, "Guest lecture", "Mech",
      "", "Seminar Hall 2", "Sathya Moorthy"),
    E("Cloud Foundations Bootcamp", "2026-07-10", 2, "Workshop", "CSE, IT",
      "KIOT AWS Academy", "Computer Lab 3", "Karthik Subramani, Suresh Babu"),
    E("Project Expo 2026", "2026-08-14", 1, "Competition", "Mech, EEE",
      "ISTE", "Central Courtyard", "Vignesh Raja, Anitha Selvam"),
    E("Robotics Hands-on Workshop", "2026-08-28", 1, "Workshop", "ECE, Mech",
      "SCINTEL", "Embedded Systems Lab", "Deepak Rajan, Vignesh Raja"),
    E("Visit to Mettur Thermal Power Station", "2026-10-23", 1, "Industrial visit", "EEE",
      "", "Mettur", "Prakash Elumalai, Anitha Selvam"),
    E("Research Paper Writing FDP", "2026-11-02", 5, "FDP", "CSE, CSBS",
      "", "Conference Hall", "Mr. T. Karthikeyan, Swathi Raman"),
    E("Bridge Design Contest", "2026-11-20", 1, "Competition", "Civil",
      "ISTE", "Structures Lab", "Nandhini Vel, Hari Prasad"),
    E("Generative AI for Engineers", "2026-12-11", 1, "Workshop", "AI&DS, CSE",
      "IEEE Computer Society", "Computer Lab 1", "Ashwin Kumar, Karthik Subramani"),
]

ALLOCATED = [
    E("Embedded Systems Winter School", "2026-12-21", 3, "Workshop", "ECX, ECE",
      "SCINTEL", "Embedded Systems Lab", "Nithya Balan, Deepak Rajan"),
    E("Cybersecurity Awareness Session", "2027-01-08", 1, "Seminar", "IT, CSE",
      "CISCO Networking Academy", "Seminar Hall 1", "Suresh Babu, Arun Prakash"),
    E("Pongal Celebration", "2027-01-13", 1, "Cultural", "CSBS",
      "Synergy Squad", "Central Courtyard", "Joseph Antony, Swathi Raman"),
    E("Mobile App Design Sprint", "2027-01-22", 2, "Workshop", "CSE",
      "Web and Mobile App Club", "Computer Lab 3", "Divya Natarajan, Karthik Subramani"),
    E("Building Information Modelling Workshop", "2027-02-04", 2, "Workshop", "Civil",
      "", "Computer Lab 2", "Hari Prasad"),
    E("National Conference on Sustainable Engineering", "2027-02-18", 2, "Conference",
      "Mech, Civil, EEE", "ISTE", "Main Auditorium",
      "Sathya Moorthy, Nandhini Vel, Prakash Elumalai"),
    E("Machine Learning Model Clinic", "2027-02-26", 1, "Workshop", "AI&DS",
      "IEEE Computer Society", "Computer Lab 1", "Priya Dharshini"),
    E("Technical Symposium 2027", "2027-03-26", 2, "Competition", "CSE, IT, ECE",
      "SCINTEL, ISTE", "Main Auditorium",
      "Arun Prakash, Karthik Subramani, Gayathri Mani, Kavitha Murugan"),
]

NO_IN_CHARGE = [
    E("Agentic AI Workshop", "2027-02-05", 2, "Workshop", "CSE, AI&DS",
      "KIOT AWS Academy", "Computer Lab 3", added_by="Arun Prakash"),
    E("Annual Sports Meet", "2027-03-05", 1, "Sports", "Mech",
      "Synergy Squad", "College Ground"),
    E("Careers in Power Systems", "2027-04-09", 1, "Guest lecture", "EEE",
      "", "Seminar Hall 2", added_by="Anitha Selvam"),
    E("Chip Design Flow Lecture", "2027-04-16", 1, "Guest lecture", "ECE",
      "IEEE Computer Society", "Seminar Hall 2", added_by="Kavitha Murugan"),
    E("Business Analytics Seminar", "2027-04-23", 1, "Seminar", "CSBS",
      "Oracle Academy", "Seminar Hall 1"),
    E("Farewell Cultural Evening", "2027-06-04", 1, "Cultural", "CSE, IT, CSBS",
      "Synergy Squad", "Main Auditorium"),
]

WAITING = [
    E("Git and GitHub Basics", "2027-01-29", 1, None, "CSE, IT",
      "Web and Mobile App Club", added_by="Divya Natarajan", state="pending"),
    E("Open Source Contribution Day", "2027-02-20", 1, None, "CSE",
      "SCINTEL, IEEE Computer Society", added_by="Karthik Subramani", state="pending"),
    E("Electric Vehicle Workshop", "2027-02-11", 2, None, "EEE, Mech",
      "ISTE", added_by="Prakash Elumalai", state="pending"),
    E("Antenna Design Workshop", "2027-03-11", 1, None, "ECE",
      "", added_by="Deepak Rajan", state="pending"),
    E("3D Printing Basics", "2027-03-18", 1, None, "Mech, ECX",
      "", added_by="Vignesh Raja", state="pending"),
    E("Routing and Switching Challenge", "2027-03-12", 1, None, "IT",
      "CISCO Networking Academy", added_by="Gayathri Mani", state="pending"),
    E("Data Visualisation Contest", "2027-03-19", 1, None, "AI&DS, CSBS",
      "", added_by="Ashwin Kumar", state="pending"),
    E("Drone Building Workshop", "2027-04-02", 2, None, "ECX",
      "SCINTEL", added_by="Rahul Srinivas", state="pending"),
    E("Weekend Coding Marathon", "2027-02-13", 2, None, "CSE, AI&DS",
      "SCINTEL", added_by="Karthik Subramani", state="returned",
      reason="This clashes with the second internal assessment. "
             "Please pick a date after 20 February."),
    E("Green Building Site Visit", "2027-03-04", 1, None, "Civil",
      "", added_by="Nandhini Vel", state="returned",
      reason="Please confirm the site and the number of students first."),
]

EVENTS = PAST + ALLOCATED + NO_IN_CHARGE + WAITING
