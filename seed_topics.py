"""
seed_topics.py  Full topic syllabus seeder for ALL subjects.
Run once after database.py to populate subject_topics with difficulty scores.

Usage:
    python seed_topics.py
"""

import os
import sqlite3

_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")
con = sqlite3.connect(_DB_PATH)
cur = con.cursor()

# Safety: Clear existing topics to avoid duplicates
cur.execute("DELETE FROM subject_topics")
print("[SEED] Cleared existing topics...")

topics = [

    # ==================== DSA ====================
    ("DSA", "Arrays",              "Easy",   1),
    ("DSA", "Strings",             "Easy",   1),
    ("DSA", "Two Pointers",        "Medium", 2),
    ("DSA", "Sliding Window",      "Medium", 2),
    ("DSA", "Recursion",           "Medium", 2),
    ("DSA", "Backtracking",        "Hard",   3),
    ("DSA", "Linked List",         "Easy",   1),
    ("DSA", "Stack",               "Easy",   1),
    ("DSA", "Queue",               "Easy",   1),
    ("DSA", "Hashing",             "Medium", 2),
    ("DSA", "Binary Search",       "Medium", 2),
    ("DSA", "Heap",                "Medium", 2),
    ("DSA", "Greedy",              "Medium", 2),
    ("DSA", "Trees",               "Medium", 2),
    ("DSA", "Binary Search Tree",  "Medium", 2),
    ("DSA", "Trie",                "Hard",   3),
    ("DSA", "Graph BFS/DFS",       "Hard",   3),
    ("DSA", "Topological Sort",    "Hard",   3),
    ("DSA", "Shortest Path",       "Hard",   3),
    ("DSA", "Dynamic Programming", "Hard",   3),
    ("DSA", "Bit Manipulation",    "Medium", 2),

    # ==================== Basic DSA (Frontend role) ====================
    ("Basic DSA", "Arrays",         "Easy",   1),
    ("Basic DSA", "Strings",        "Easy",   1),
    ("Basic DSA", "Linked List",    "Easy",   1),
    ("Basic DSA", "Stack & Queue",  "Medium", 2),
    ("Basic DSA", "Hashing",        "Medium", 2),
    ("Basic DSA", "Binary Search",  "Medium", 2),
    ("Basic DSA", "Sorting",        "Medium", 2),
    ("Basic DSA", "Recursion",      "Medium", 2),

    # ==================== DBMS ====================
    ("DBMS", "ER Model",              "Easy",   1),
    ("DBMS", "Relational Model",      "Easy",   1),
    ("DBMS", "Normalization",         "Medium", 2),
    ("DBMS", "Functional Dependency", "Medium", 2),
    ("DBMS", "SQL Basics",            "Easy",   1),
    ("DBMS", "Joins",                 "Medium", 2),
    ("DBMS", "Subqueries",            "Medium", 2),
    ("DBMS", "Indexing",              "Hard",   3),
    ("DBMS", "Transactions",          "Hard",   3),
    ("DBMS", "ACID Properties",       "Medium", 2),
    ("DBMS", "Concurrency Control",   "Hard",   3),
    ("DBMS", "Deadlocks",             "Hard",   3),
    ("DBMS", "Query Optimization",    "Hard",   3),

    # ==================== Operating System ====================
    ("Operating System", "Process vs Thread",          "Easy",   1),
    ("Operating System", "Process Scheduling",         "Medium", 2),
    ("Operating System", "CPU Scheduling Algorithms",  "Medium", 2),
    ("Operating System", "Synchronization",            "Hard",   3),
    ("Operating System", "Mutex & Semaphore",          "Hard",   3),
    ("Operating System", "Deadlocks",                  "Medium", 2),
    ("Operating System", "Banker's Algorithm",         "Hard",   3),
    ("Operating System", "Memory Management",          "Hard",   3),
    ("Operating System", "Paging",                     "Medium", 2),
    ("Operating System", "Segmentation",               "Medium", 2),
    ("Operating System", "Virtual Memory",             "Hard",   3),
    ("Operating System", "File Systems",               "Medium", 2),
    ("Operating System", "Disk Scheduling",            "Medium", 2),
    ("Operating System", "System Calls",               "Easy",   1),

    # ==================== Computer Networks ====================
    ("Computer Networks", "OSI Model",            "Easy",   1),
    ("Computer Networks", "TCP/IP Model",         "Easy",   1),
    ("Computer Networks", "HTTP / HTTPS",         "Easy",   1),
    ("Computer Networks", "DNS",                  "Medium", 2),
    ("Computer Networks", "ARP",                  "Medium", 2),
    ("Computer Networks", "Routing Algorithms",   "Hard",   3),
    ("Computer Networks", "Subnetting",           "Medium", 2),
    ("Computer Networks", "TCP vs UDP",           "Easy",   1),
    ("Computer Networks", "Congestion Control",   "Hard",   3),
    ("Computer Networks", "Socket Programming",   "Hard",   3),
    ("Computer Networks", "SSL/TLS",              "Hard",   3),

    # ==================== OOPs ====================
    ("OOPs", "Classes & Objects",       "Easy",   1),
    ("OOPs", "Encapsulation",           "Easy",   1),
    ("OOPs", "Abstraction",             "Medium", 2),
    ("OOPs", "Inheritance",             "Medium", 2),
    ("OOPs", "Polymorphism",            "Medium", 2),
    ("OOPs", "Constructor/Destructor",  "Easy",   1),
    ("OOPs", "Method Overloading",      "Medium", 2),
    ("OOPs", "Method Overriding",       "Medium", 2),
    ("OOPs", "Virtual Functions",       "Hard",   3),
    ("OOPs", "Interfaces",              "Medium", 2),
    ("OOPs", "SOLID Principles",        "Hard",   3),
    ("OOPs", "Design Patterns Basics",  "Hard",   3),

    # ==================== SQL ====================
    ("SQL", "Basic Queries",       "Easy",   1),
    ("SQL", "Filtering",           "Easy",   1),
    ("SQL", "Joins",               "Medium", 2),
    ("SQL", "Group By",            "Medium", 2),
    ("SQL", "Aggregate Functions", "Medium", 2),
    ("SQL", "Subqueries",          "Medium", 2),
    ("SQL", "Views",               "Medium", 2),
    ("SQL", "Stored Procedures",   "Hard",   3),
    ("SQL", "Triggers",            "Hard",   3),
    ("SQL", "Indexing",            "Hard",   3),
    ("SQL", "Query Optimization",  "Hard",   3),

    # ==================== Backend Development ====================
    ("Backend Development", "REST APIs",      "Easy",   1),
    ("Backend Development", "MVC Architecture","Medium", 2),
    ("Backend Development", "Authentication", "Medium", 2),
    ("Backend Development", "JWT",            "Medium", 2),
    ("Backend Development", "Middleware",     "Medium", 2),
    ("Backend Development", "Error Handling", "Easy",   1),
    ("Backend Development", "Pagination",     "Medium", 2),
    ("Backend Development", "File Upload",    "Medium", 2),
    ("Backend Development", "API Security",   "Hard",   3),
    ("Backend Development", "Logging",        "Easy",   1),

    # ==================== Frontend Development ====================
    ("Frontend Development", "HTML Basics",       "Easy",   1),
    ("Frontend Development", "CSS Flexbox",       "Medium", 2),
    ("Frontend Development", "CSS Grid",          "Medium", 2),
    ("Frontend Development", "Responsive Design", "Medium", 2),
    ("Frontend Development", "JavaScript Basics", "Easy",   1),
    ("Frontend Development", "DOM Manipulation",  "Medium", 2),
    ("Frontend Development", "Async JavaScript",  "Hard",   3),
    ("Frontend Development", "Fetch API",         "Medium", 2),
    ("Frontend Development", "React Components",  "Medium", 2),
    ("Frontend Development", "State Management",  "Hard",   3),

    # ==================== JavaScript ====================
    ("JavaScript", "Variables & Scope",   "Easy",   1),
    ("JavaScript", "Functions",           "Easy",   1),
    ("JavaScript", "Closures",            "Hard",   3),
    ("JavaScript", "Promises & Async",    "Hard",   3),
    ("JavaScript", "Event Loop",          "Hard",   3),
    ("JavaScript", "DOM Manipulation",    "Medium", 2),
    ("JavaScript", "ES6+ Features",       "Medium", 2),
    ("JavaScript", "Error Handling",      "Medium", 2),
    ("JavaScript", "Prototype Chain",     "Hard",   3),
    ("JavaScript", "Modules",             "Medium", 2),

    # ==================== React ====================
    ("React", "JSX Basics",         "Easy",   1),
    ("React", "Components",         "Easy",   1),
    ("React", "Props & State",      "Medium", 2),
    ("React", "Hooks (useState)",   "Medium", 2),
    ("React", "Hooks (useEffect)",  "Medium", 2),
    ("React", "Context API",        "Hard",   3),
    ("React", "React Router",       "Medium", 2),
    ("React", "Performance Opt.",   "Hard",   3),
    ("React", "Redux Basics",       "Hard",   3),

    # ==================== HTML/CSS ====================
    ("HTML/CSS", "Semantic HTML",      "Easy",   1),
    ("HTML/CSS", "CSS Box Model",      "Easy",   1),
    ("HTML/CSS", "Flexbox",           "Medium", 2),
    ("HTML/CSS", "CSS Grid",          "Medium", 2),
    ("HTML/CSS", "Responsive Design", "Medium", 2),
    ("HTML/CSS", "CSS Animations",    "Hard",   3),
    ("HTML/CSS", "CSS Variables",     "Medium", 2),
    ("HTML/CSS", "Media Queries",     "Medium", 2),

    # ==================== Frontend System Design ====================
    ("Frontend System Design", "Component Architecture", "Medium", 2),
    ("Frontend System Design", "State Management",       "Hard",   3),
    ("Frontend System Design", "Code Splitting",         "Hard",   3),
    ("Frontend System Design", "Performance Metrics",    "Hard",   3),
    ("Frontend System Design", "Lazy Loading",           "Medium", 2),
    ("Frontend System Design", "Web Security Basics",    "Medium", 2),
    ("Frontend System Design", "CDN Usage",              "Easy",   1),

    # ==================== System Design ====================
    ("System Design", "Scalability Basics",  "Medium", 2),
    ("System Design", "Load Balancing",      "Medium", 2),
    ("System Design", "Caching",             "Medium", 2),
    ("System Design", "Database Scaling",    "Hard",   3),
    ("System Design", "Sharding",            "Hard",   3),
    ("System Design", "CAP Theorem",         "Hard",   3),
    ("System Design", "Microservices",       "Hard",   3),
    ("System Design", "API Gateway",         "Medium", 2),
    ("System Design", "Rate Limiting",       "Medium", 2),
    ("System Design", "Message Queues",      "Hard",   3),
    ("System Design", "Event-Driven Design", "Hard",   3),

    # ==================== Python ====================
    ("Python", "Syntax & Basics",       "Easy",   1),
    ("Python", "Data Structures",       "Easy",   1),
    ("Python", "OOP in Python",         "Medium", 2),
    ("Python", "File Handling",         "Easy",   1),
    ("Python", "Decorators",            "Hard",   3),
    ("Python", "Generators",            "Hard",   3),
    ("Python", "List Comprehension",    "Medium", 2),
    ("Python", "Exception Handling",    "Medium", 2),
    ("Python", "NumPy Basics",          "Medium", 2),
    ("Python", "Pandas Basics",         "Medium", 2),
    ("Python", "Virtual Environments",  "Easy",   1),

    # ==================== Machine Learning ====================
    ("Machine Learning", "Supervised Learning",      "Medium", 2),
    ("Machine Learning", "Regression",               "Medium", 2),
    ("Machine Learning", "Classification",           "Medium", 2),
    ("Machine Learning", "Decision Trees",           "Medium", 2),
    ("Machine Learning", "Ensemble Methods",         "Hard",   3),
    ("Machine Learning", "Neural Networks Basics",   "Hard",   3),
    ("Machine Learning", "Unsupervised Learning",    "Hard",   3),
    ("Machine Learning", "Model Evaluation",         "Medium", 2),
    ("Machine Learning", "Feature Engineering",      "Hard",   3),
    ("Machine Learning", "Overfitting/Regularization","Hard",  3),

    # ==================== Statistics ====================
    ("Statistics", "Descriptive Statistics",   "Easy",   1),
    ("Statistics", "Probability Basics",       "Medium", 2),
    ("Statistics", "Distributions",            "Medium", 2),
    ("Statistics", "Hypothesis Testing",       "Hard",   3),
    ("Statistics", "Correlation & Regression", "Hard",   3),
    ("Statistics", "Bayes Theorem",            "Hard",   3),
    ("Statistics", "Central Limit Theorem",    "Medium", 2),

    # ==================== Data Processing ====================
    ("Data Processing", "Data Cleaning",      "Easy",   1),
    ("Data Processing", "Pandas Operations",  "Medium", 2),
    ("Data Processing", "Data Transformation","Medium", 2),
    ("Data Processing", "Merging Datasets",   "Medium", 2),
    ("Data Processing", "Missing Values",     "Medium", 2),
    ("Data Processing", "Feature Scaling",    "Hard",   3),
    ("Data Processing", "Encoding",           "Medium", 2),

    # ==================== Data Modeling ====================
    ("Data Modeling", "Star Schema",          "Medium", 2),
    ("Data Modeling", "Snowflake Schema",     "Hard",   3),
    ("Data Modeling", "Dimensional Modeling", "Hard",   3),
    ("Data Modeling", "Fact & Dimension Tables","Medium",2),
    ("Data Modeling", "Data Warehousing",     "Hard",   3),
    ("Data Modeling", "ETL Pipelines",        "Hard",   3),
    ("Data Modeling", "Data Lake Basics",     "Medium", 2),

    # ==================== Big Data ====================
    ("Big Data", "Hadoop Basics",   "Medium", 2),
    ("Big Data", "MapReduce",       "Hard",   3),
    ("Big Data", "Apache Spark",    "Hard",   3),
    ("Big Data", "Kafka Basics",    "Hard",   3),
    ("Big Data", "HDFS",            "Medium", 2),
    ("Big Data", "Hive",            "Medium", 2),
    ("Big Data", "Data Streaming",  "Hard",   3),

    # ==================== Linux ====================
    ("Linux", "Basic Commands",     "Easy",   1),
    ("Linux", "File Permissions",   "Easy",   1),
    ("Linux", "Shell Scripting",    "Medium", 2),
    ("Linux", "Process Management", "Medium", 2),
    ("Linux", "Networking Commands","Medium", 2),
    ("Linux", "Cron Jobs",          "Medium", 2),
    ("Linux", "Systemd",            "Hard",   3),
    ("Linux", "Package Management", "Easy",   1),

    # ==================== Docker ====================
    ("Docker", "Containers vs VMs",  "Easy",   1),
    ("Docker", "Dockerfile",         "Medium", 2),
    ("Docker", "Docker Images",      "Medium", 2),
    ("Docker", "Docker Compose",     "Medium", 2),
    ("Docker", "Networking",         "Hard",   3),
    ("Docker", "Volumes",            "Medium", 2),
    ("Docker", "Docker Registry",    "Medium", 2),
    ("Docker", "Container Security", "Hard",   3),

    # ==================== CI/CD ====================
    ("CI/CD", "Pipelines Basics",  "Easy",   1),
    ("CI/CD", "GitHub Actions",    "Medium", 2),
    ("CI/CD", "Jenkins",           "Medium", 2),
    ("CI/CD", "GitLab CI",         "Medium", 2),
    ("CI/CD", "Testing in CI",     "Medium", 2),
    ("CI/CD", "Deployment Strategies","Hard",3),
    ("CI/CD", "Blue-Green Deploy", "Hard",   3),
    ("CI/CD", "Rollback Strategies","Hard",  3),

    # ==================== Cloud ====================
    ("Cloud", "Cloud Concepts",      "Easy",   1),
    ("Cloud", "AWS Basics",          "Medium", 2),
    ("Cloud", "S3 & EC2",            "Medium", 2),
    ("Cloud", "IAM & Security",      "Hard",   3),
    ("Cloud", "Serverless",          "Hard",   3),
    ("Cloud", "Auto Scaling",        "Hard",   3),
    ("Cloud", "Cloud Networking",    "Hard",   3),
    ("Cloud", "Cost Optimization",   "Medium", 2),

    # ==================== Scripting ====================
    ("Scripting", "Bash Basics",       "Easy",   1),
    ("Scripting", "Variables & Loops", "Medium", 2),
    ("Scripting", "Functions",         "Medium", 2),
    ("Scripting", "File Operations",   "Medium", 2),
    ("Scripting", "Regex",             "Hard",   3),
    ("Scripting", "Python Scripting",  "Medium", 2),
    ("Scripting", "Error Handling",    "Medium", 2),
    ("Scripting", "Automation",        "Hard",   3),

    # ==================== Networking (DevOps) ====================
    ("Networking", "OSI Model",        "Easy",   1),
    ("Networking", "Subnetting",       "Medium", 2),
    ("Networking", "DNS & DHCP",       "Medium", 2),
    ("Networking", "Firewalls",        "Hard",   3),
    ("Networking", "Load Balancers",   "Hard",   3),
    ("Networking", "VPN & Tunneling",  "Hard",   3),
    ("Networking", "HTTP/HTTPS",       "Easy",   1),

    # ==================== C/C++ ====================
    ("C/C++", "Pointers",           "Hard",   3),
    ("C/C++", "Memory Allocation",  "Hard",   3),
    ("C/C++", "Structs & Unions",   "Medium", 2),
    ("C/C++", "Templates",          "Hard",   3),
    ("C/C++", "STL Basics",         "Medium", 2),
    ("C/C++", "File I/O",           "Easy",   1),
    ("C/C++", "Exception Handling", "Medium", 2),
    ("C/C++", "Smart Pointers",     "Hard",   3),

    # ==================== Memory Management ====================
    ("Memory Management", "Stack vs Heap",        "Easy",   1),
    ("Memory Management", "Dynamic Allocation",   "Medium", 2),
    ("Memory Management", "Garbage Collection",   "Hard",   3),
    ("Memory Management", "Memory Leaks",         "Hard",   3),
    ("Memory Management", "Cache Memory",         "Hard",   3),
    ("Memory Management", "Virtual Memory",       "Hard",   3),
    ("Memory Management", "TLB & Page Tables",    "Hard",   3),

    # ==================== Multithreading ====================
    ("Multithreading", "Thread Basics",     "Easy",   1),
    ("Multithreading", "Thread Lifecycle",  "Medium", 2),
    ("Multithreading", "Synchronization",   "Hard",   3),
    ("Multithreading", "Mutex & Locks",     "Hard",   3),
    ("Multithreading", "Deadlock",          "Hard",   3),
    ("Multithreading", "Race Conditions",   "Hard",   3),
    ("Multithreading", "Thread Pools",      "Medium", 2),

    # ==================== Aptitude ====================
    ("Aptitude", "Percentages",              "Easy",   1),
    ("Aptitude", "Profit & Loss",            "Medium", 2),
    ("Aptitude", "Time & Work",              "Medium", 2),
    ("Aptitude", "Speed & Distance",         "Medium", 2),
    ("Aptitude", "Probability",              "Hard",   3),
    ("Aptitude", "Permutation & Combination","Hard",   3),
    ("Aptitude", "Number Series",            "Easy",   1),
    ("Aptitude", "Ratio & Proportion",       "Easy",   1),
    ("Aptitude", "Averages",                 "Easy",   1),
    ("Aptitude", "Mixtures",                 "Medium", 2),
    ("Aptitude", "Simple & Compound Interest","Medium",2),
    ("Aptitude", "Age Problems",             "Medium", 2),

    # ==================== Logical Reasoning ====================
    ("Logical Reasoning", "Coding Decoding",   "Easy",   1),
    ("Logical Reasoning", "Blood Relations",   "Easy",   1),
    ("Logical Reasoning", "Direction Sense",   "Easy",   1),
    ("Logical Reasoning", "Seating Arrangement","Medium",2),
    ("Logical Reasoning", "Syllogism",         "Medium", 2),
    ("Logical Reasoning", "Puzzles",           "Hard",   3),
    ("Logical Reasoning", "Series Completion", "Medium", 2),
    ("Logical Reasoning", "Data Sufficiency",  "Hard",   3),
    ("Logical Reasoning", "Analytical Reasoning","Hard", 3),

    # ==================== Verbal Ability ====================
    ("Verbal Ability", "Reading Comprehension", "Medium", 2),
    ("Verbal Ability", "Sentence Correction",   "Medium", 2),
    ("Verbal Ability", "Para Jumbles",          "Hard",   3),
    ("Verbal Ability", "Synonyms & Antonyms",   "Easy",   1),
    ("Verbal Ability", "Error Detection",       "Medium", 2),
    ("Verbal Ability", "Vocabulary",            "Easy",   1),
    ("Verbal Ability", "Fill in the Blanks",    "Medium", 2),
    ("Verbal Ability", "Idioms & Phrases",      "Medium", 2),

    # ==================== Communication Skills ====================
    ("Communication Skills", "Self Introduction",  "Easy",   1),
    ("Communication Skills", "HR Questions",       "Medium", 2),
    ("Communication Skills", "Body Language",      "Medium", 2),
    ("Communication Skills", "Public Speaking",    "Hard",   3),
    ("Communication Skills", "Resume Explanation", "Medium", 2),
    ("Communication Skills", "Mock Interviews",    "Hard",   3),
    ("Communication Skills", "Email Writing",      "Easy",   1),
    ("Communication Skills", "Group Discussion",   "Hard",   3),

    # ==================== Interview Preparation ====================
    ("Interview Preparation", "Common HR Questions",     "Easy",   1),
    ("Interview Preparation", "Tell Me About Yourself",  "Easy",   1),
    ("Interview Preparation", "Strengths & Weaknesses",  "Medium", 2),
    ("Interview Preparation", "Situational Questions",   "Hard",   3),
    ("Interview Preparation", "Technical Walkthrough",   "Hard",   3),
    ("Interview Preparation", "Salary Negotiation",      "Medium", 2),
    ("Interview Preparation", "Company Research",        "Easy",   1),
    ("Interview Preparation", "Resume Building",         "Medium", 2),
    ("Interview Preparation", "Mock Technical Interview","Hard",   3),

]

cur.executemany(
    """
    INSERT INTO subject_topics (subject, topic_name, difficulty, difficulty_score)
    VALUES (?, ?, ?, ?)
    """,
    topics
)

con.commit()
con.close()

total = len(topics)
print(f"[OK] Seeded {total} topics across all subjects successfully!")
print("   Subjects covered: DSA, DBMS, OS, CN, OOPs, SQL, Backend Dev, Frontend Dev,")
print("   JavaScript, React, HTML/CSS, System Design, Python, ML, Statistics,")
print("   Data Engineering, DevOps, Systems, Aptitude, Logical Reasoning,")
print("   Verbal Ability, Communication Skills, Interview Preparation + more.")
