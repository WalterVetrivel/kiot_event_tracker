"""Departments, clubs, categories and people for the demo.

Only the CSE HOD is a real person. Every other name is made up.
"""

# Code, name, HOD, faculty
DEPARTMENTS = [
    (
        "CSE",
        "Computer Science and Engineering",
        "Mr. T. Karthikeyan",
        ["Karthik Subramani", "Divya Natarajan", "Arun Prakash"],
    ),
    (
        "EEE",
        "Electrical and Electronics Engineering",
        "Dr. Senthil Vel",
        ["Anitha Selvam", "Prakash Elumalai"],
    ),
    (
        "ECE",
        "Electronics and Communication Engineering",
        "Dr. Ramesh Kannan",
        ["Kavitha Murugan", "Deepak Rajan"],
    ),
    (
        "Mech",
        "Mechanical Engineering",
        "Dr. Gopal Krishnan",
        ["Vignesh Raja", "Sathya Moorthy"],
    ),
    ("Civil", "Civil Engineering", "Dr. Revathi Mohan", ["Hari Prasad", "Nandhini Vel"]),
    ("IT", "Information Technology", "Dr. Lakshmi Venkat", ["Suresh Babu", "Gayathri Mani"]),
    (
        "CSBS",
        "Computer Science and Business Systems",
        "Dr. Janaki Iyer",
        ["Joseph Antony", "Swathi Raman"],
    ),
    (
        "AI&DS",
        "Artificial Intelligence and Data Science",
        "Dr. Naveen Chandran",
        ["Priya Dharshini", "Ashwin Kumar"],
    ),
    (
        "ECX",
        "Electronics and Computer Engineering",
        "Dr. Meena Raghavan",
        ["Nithya Balan", "Rahul Srinivas"],
    ),
]

CLUBS = [
    "KIOT AWS Academy",
    "Oracle Academy",
    "CISCO Networking Academy",
    "SCINTEL",
    "IEEE Computer Society",
    "ISTE",
    "Web and Mobile App Club",
    "Synergy Squad",
]

# Name, and whether a resource person profile is needed
CATEGORIES = [
    ("Workshop", True),
    ("Guest lecture", True),
    ("Seminar", True),
    ("FDP", True),
    ("Hackathon", True),
    ("Competition", False),
    ("Conference", True),
    ("Industrial visit", False),
    ("Cultural", False),
    ("Sports", False),
    ("Outreach", False),
]
