"""Readiness v2.1 -- in-app task content (questions, modules, lists).

Plain data, no database. Each quiz question is (text, [options], index_of_right_answer).
Edit here to change what students see; no migration needed.
"""

# ── Interest check (Class 10): 12 statements, answer 0 / 1 / 2 ───────────────
INTEREST_THEMES = {
    'tech': 'Technology & Engineering', 'science': 'Science & Health', 'business': 'Business & Money',
    'creative': 'Art, Design & Media', 'people': 'People, Teaching & Service', 'public': 'Law, Government & Defence',
}
INTEREST_ITEMS = [
    ('tech', 'I enjoy taking things apart to see how they work.'),
    ('tech', 'I like making apps, games or websites, or want to learn how.'),
    ('science', 'I enjoy biology, the human body or helping sick people get better.'),
    ('science', 'I like doing experiments and finding out why things happen.'),
    ('business', 'I like selling, bargaining or starting small money-making ideas.'),
    ('business', 'I enjoy working with numbers, savings or budgets.'),
    ('creative', 'I love drawing, designing, editing videos or making music.'),
    ('creative', 'I like writing stories, posts or scripts.'),
    ('people', 'I enjoy teaching or explaining things to other people.'),
    ('people', 'I like helping my community and solving other people\'s problems.'),
    ('public', 'I am interested in laws, debates or how the government works.'),
    ('public', 'I would like to serve in the police, army or a government job.'),
]

# ── Readiness check: 4 short parts, each answered 1 (not yet) to 4 (fully) ───
READINESS_PARTS = [
    ('know_yourself', 'Know yourself', [
        'I can name three things I am good at.', 'I know what kind of work I enjoy.', 'I know what matters most to me in a career.']),
    ('know_options', 'Know your options', [
        'I know at least three paths I could take after this stage.', 'I know what each path needs (marks, exams, skills).',
        'I have talked to someone who works in a path I like.']),
    ('make_a_plan', 'Make a plan', [
        'I have a goal for the next 12 months.', 'I know my next three steps.', 'I know the dates that matter (exams, forms, fees).']),
    ('take_action', 'Take action', [
        'I study or practise on a regular schedule.', 'I finished something useful this month (a project, test or course).',
        'I ask for help when I am stuck.']),
]

GOAL_TYPES = {'stream': 'Stream / course', 'college': 'College', 'domain': 'Domain', 'role': 'Job role'}

DOMAINS = {
    'software': 'Software & IT', 'data': 'Data & AI', 'engineering': 'Core Engineering',
    'business': 'Business & Marketing', 'finance': 'Finance & Accounting', 'design': 'Design & Creative',
}

# ── Stream explorer (Class 10): 8 modules, 3 questions each, pass 2 of 3 ─────
STREAMS = [
    ('mpc', 'MPC (Maths, Physics, Chemistry)',
     'MPC is an Intermediate group for students who like maths and science. It leads to B.Tech and engineering, architecture and pure science degrees. Engineering entrance exams include JEE Main and the state EAMCET.',
     [('Which three subjects are in MPC?', ['Maths, Physics, Chemistry', 'Maths, Politics, Civics', 'Medicine, Physics, Computers', 'Music, Physics, Chemistry'], 0),
      ('MPC is the usual route to which degree?', ['MBBS', 'B.Tech / Engineering', 'LLB', 'B.Com'], 1),
      ('Which exam is commonly written for engineering admission?', ['NEET', 'CLAT', 'JEE Main', 'CA Foundation'], 2)]),
    ('bipc', 'BiPC (Biology, Physics, Chemistry)',
     'BiPC is for students who like biology and health. It leads to MBBS, BDS, pharmacy, nursing, agriculture and life sciences. Admission to MBBS is through NEET UG.',
     [('Which exam gives admission to MBBS?', ['JEE Main', 'NEET UG', 'CLAT', 'NATA'], 1),
      ('Which subject is in BiPC but not in MPC?', ['Maths', 'Chemistry', 'Biology', 'Physics'], 2),
      ('Which career fits BiPC?', ['Doctor or pharmacist', 'Chartered Accountant', 'Architect only', 'Pilot only'], 0)]),
    ('mec', 'MEC (Maths, Economics, Commerce)',
     'MEC suits students who like numbers and business. It leads to B.Com, BBA, Chartered Accountancy (CA), cost accountancy, economics and data careers.',
     [('Which body conducts the Chartered Accountant (CA) course?', ['ICAI', 'AICTE', 'NTA', 'UGC'], 0),
      ('MEC leads naturally to which course?', ['B.Com / BBA', 'MBBS', 'B.Arch', 'B.Pharm'], 0),
      ('Which subject is in MEC?', ['Economics', 'Zoology', 'Botany', 'Geology'], 0)]),
    ('cec', 'CEC (Civics, Economics, Commerce)',
     'CEC mixes social studies with commerce. It leads to B.Com, law (LLB and CLAT), management and government careers.',
     [('Which entrance exam is commonly used for 5-year law courses?', ['CLAT', 'NEET', 'JEE', 'GATE'], 0),
      ('Which subject is in CEC?', ['Civics', 'Physics', 'Biology', 'Chemistry'], 0),
      ('CEC students can go on to study:', ['B.Com or Law', 'Only medicine', 'Only engineering', 'Nothing after 12th'], 0)]),
    ('hec', 'HEC (History, Economics, Civics)',
     'HEC is a humanities group. It leads to BA courses, civil services preparation (UPSC and state exams), teaching, journalism, law and social work.',
     [('Which exam is for IAS and IPS officers?', ['UPSC Civil Services', 'JEE Main', 'NEET', 'CA Foundation'], 0),
      ('Which subject is in HEC?', ['History', 'Chemistry', 'Accountancy', 'Biology'], 0),
      ('A good career for HEC students is:', ['Teacher or journalist', 'Surgeon', 'Mechanical engineer', 'Pharmacist'], 0)]),
    ('poly', 'Polytechnic Diploma',
     'A polytechnic diploma is a 3-year technical course you can join right after Class 10. You learn hands-on engineering skills, can start work early, or join B.Tech in the second year through lateral entry.',
     [('How long is a polytechnic diploma?', ['1 year', '3 years', '6 years', '10 months'], 1),
      ('When can you join a polytechnic diploma?', ['After Class 10', 'Only after graduation', 'Only after Class 12', 'After B.Tech'], 0),
      ('What can a diploma holder do later?', ['Join B.Tech in the 2nd year (lateral entry)', 'Nothing more', 'Only become a doctor', 'Only join the army'], 0)]),
    ('iti', 'ITI (Industrial Training Institute)',
     'ITI courses train you in a trade such as electrician, fitter, welder or mechanic. They take one to two years after Class 10 and lead to jobs in industry, railways and self-employment.',
     [('ITI teaches mainly:', ['Trade skills like electrician and fitter', 'Medicine', 'Law', 'Accountancy theory'], 0),
      ('How long do most ITI courses take?', ['1 to 2 years', '8 years', '1 month', '5 years'], 0),
      ('An ITI course can lead to:', ['A skilled job or your own workshop', 'Only a government exam', 'A medical degree', 'A law degree'], 0)]),
    ('creative', 'Design, Arts & Creative careers',
     'Creative careers include graphic design, animation, fashion, architecture and media. Many have entrance exams such as NID DAT, UCEED and NATA, and a good portfolio matters as much as marks.',
     [('Which exam is for architecture admission?', ['NATA', 'NEET', 'CLAT', 'EAMCET Medical'], 0),
      ('For creative courses, what often matters besides marks?', ['Your portfolio', 'Your height', 'Nothing', 'Your phone brand'], 0),
      ('Which career is creative?', ['Animator or graphic designer', 'Chartered Accountant', 'Pharmacist', 'Civil judge'], 0)]),
]

# ── Skill quiz (Class 10): pool of aptitude questions, 5 per attempt, pass 3 ──
APTITUDE = [
    ('What is 15% of 200?', ['20', '25', '30', '35'], 2),
    ('Next number: 2, 4, 8, 16, ?', ['18', '24', '32', '30'], 2),
    ('A train goes 60 km in 1 hour. How far in 2.5 hours?', ['120 km', '150 km', '140 km', '180 km'], 1),
    ('Which word is the odd one out? Apple, Mango, Carrot, Banana', ['Apple', 'Mango', 'Carrot', 'Banana'], 2),
    ('If 5 pens cost 50 rupees, what do 8 pens cost?', ['70', '75', '80', '85'], 2),
    ('Find the missing number: 3, 6, 9, ?, 15', ['10', '11', '12', '13'], 2),
    ('Book is to reading as fork is to:', ['Eating', 'Writing', 'Cooking', 'Drinking'], 0),
    ('What is the square of 12?', ['124', '144', '154', '164'], 1),
    ('A shop gives 20% off on a 500 rupee shirt. What is the price now?', ['350', '400', '420', '450'], 1),
    ('Which is the largest: 3/4, 2/3, 5/8, 1/2?', ['3/4', '2/3', '5/8', '1/2'], 0),
    ('If today is Monday, what day is it after 10 days?', ['Wednesday', 'Thursday', 'Friday', 'Saturday'], 1),
    ('Pick the next letter: A, C, E, G, ?', ['H', 'I', 'J', 'K'], 1),
    ('What is the average of 10, 20 and 30?', ['15', '20', '25', '30'], 1),
    ('Water boils at what temperature at sea level?', ['50 C', '80 C', '100 C', '120 C'], 2),
    ('Which gas do plants take in for photosynthesis?', ['Oxygen', 'Nitrogen', 'Carbon dioxide', 'Hydrogen'], 2),
    ('A rectangle is 8 cm long and 5 cm wide. What is its area?', ['26 sq cm', '40 sq cm', '13 sq cm', '80 sq cm'], 1),
    ('If 3 workers finish a job in 12 days, how long do 6 workers take?', ['3 days', '6 days', '9 days', '24 days'], 1),
    ('Which number is divisible by 9?', ['123', '234', '345', '456'], 1),
    ('Choose the synonym of "rapid":', ['Slow', 'Quick', 'Heavy', 'Quiet'], 1),
    ('What is 7 x 8?', ['54', '56', '58', '64'], 1),
]

# ── Domain skill tests: 5 questions per domain, basic and advanced ───────────
SKILL_TESTS = {
    'software': {
        'basic': [
            ('What does HTML describe on a web page?', ['Its structure and content', 'Its database', 'Its server speed', 'Its password'], 0),
            ('Which of these is a programming loop?', ['for', 'href', 'div', 'png'], 0),
            ('What does a variable do?', ['Stores a value', 'Prints a page', 'Deletes a file', 'Draws a button'], 0),
            ('What is Git used for?', ['Tracking changes in code', 'Editing photos', 'Sending email', 'Hosting music'], 0),
            ('Which is a database language?', ['SQL', 'CSS', 'HTTP', 'PDF'], 0)],
        'advanced': [
            ('What is the time complexity of binary search on a sorted array?', ['O(n)', 'O(log n)', 'O(n log n)', 'O(1)'], 1),
            ('Which HTTP method is normally used to create a new resource?', ['GET', 'POST', 'DELETE', 'HEAD'], 1),
            ('What does an index do in a database?', ['Speeds up lookups', 'Encrypts the table', 'Deletes duplicates', 'Backs up data'], 0),
            ('Which data structure works first-in first-out?', ['Stack', 'Queue', 'Tree', 'Graph'], 1),
            ('What is a REST API?', ['A way for programs to talk over HTTP', 'A type of database', 'A CSS framework', 'A text editor'], 0)],
    },
    'data': {
        'basic': [
            ('What is the average of 4, 6 and 8?', ['5', '6', '7', '8'], 1),
            ('Which tool is common for tables of data?', ['Spreadsheet', 'Paint', 'Calculator only', 'Notepad'], 0),
            ('A bar chart is best for:', ['Comparing categories', 'Showing a map', 'Sending email', 'Storing files'], 0),
            ('What is a dataset?', ['A collection of data', 'A type of chart', 'A computer virus', 'A programming error'], 0),
            ('Which language is popular for data work?', ['Python', 'HTML only', 'Photoshop', 'Excel only'], 0)],
        'advanced': [
            ('Which metric is used for classification accuracy?', ['Accuracy / F1 score', 'Median income', 'Bandwidth', 'Frame rate'], 0),
            ('What does overfitting mean?', ['Model memorises training data and does poorly on new data', 'Model is too small', 'Data is missing', 'Model trains too fast'], 0),
            ('What is the median of 3, 9, 4, 7, 5?', ['4', '5', '6', '7'], 1),
            ('Which is used to split data for testing a model?', ['Train/test split', 'Compression', 'Encryption', 'Formatting'], 0),
            ('SQL GROUP BY is used to:', ['Aggregate rows by a column', 'Delete rows', 'Create a user', 'Rename a table'], 0)],
    },
    'engineering': {
        'basic': [
            ('Ohm\'s law relates voltage, current and:', ['Resistance', 'Mass', 'Pressure', 'Volume'], 0),
            ('The SI unit of force is:', ['Newton', 'Watt', 'Joule', 'Pascal'], 0),
            ('Which is a simple machine?', ['Lever', 'Laptop', 'Router', 'Printer'], 0),
            ('A circuit with a break in it is called:', ['Open circuit', 'Short circuit', 'Parallel circuit', 'Series circuit'], 0),
            ('Which material is a good conductor?', ['Copper', 'Rubber', 'Glass', 'Wood'], 0)],
        'advanced': [
            ('The unit of electrical power is:', ['Watt', 'Ohm', 'Farad', 'Tesla'], 0),
            ('Two 10 ohm resistors in parallel give:', ['20 ohm', '10 ohm', '5 ohm', '2 ohm'], 2),
            ('Stress is defined as:', ['Force per unit area', 'Force x distance', 'Mass x speed', 'Work per time'], 0),
            ('Which law says energy cannot be created or destroyed?', ['First law of thermodynamics', 'Ohm\'s law', 'Hooke\'s law', 'Boyle\'s law'], 0),
            ('A transformer works on:', ['Mutual induction', 'Friction', 'Chemical reaction', 'Radioactivity'], 0)],
    },
    'business': {
        'basic': [
            ('What does a brand help customers do?', ['Recognise and trust a product', 'Pay less tax', 'Skip delivery', 'Avoid reviews'], 0),
            ('Profit is:', ['Revenue minus costs', 'Revenue plus costs', 'Costs only', 'Tax only'], 0),
            ('Which is a marketing channel?', ['Social media', 'Boiler', 'Gearbox', 'Soldering iron'], 0),
            ('A customer is someone who:', ['Buys your product or service', 'Makes your product', 'Sets the tax', 'Prints invoices'], 0),
            ('SWOT stands for Strengths, Weaknesses, Opportunities and:', ['Threats', 'Targets', 'Taxes', 'Trends'], 0)],
        'advanced': [
            ('Customer acquisition cost (CAC) is:', ['Cost to win one new customer', 'Cost of a product', 'Monthly rent', 'Tax on sales'], 0),
            ('A product that meets one need well for one group is positioned using:', ['A niche target market', 'Random pricing', 'No research', 'Only discounts'], 0),
            ('Which metric shows repeat customers?', ['Retention rate', 'Bounce rate only', 'Page size', 'CPU use'], 0),
            ('The 4 Ps of marketing are product, price, place and:', ['Promotion', 'People only', 'Profit', 'Packaging'], 0),
            ('A / B testing compares:', ['Two versions to see which performs better', 'Two taxes', 'Two employees', 'Two banks'], 0)],
    },
    'finance': {
        'basic': [
            ('Simple interest on 1000 at 10% for 2 years is:', ['100', '150', '200', '250'], 2),
            ('A balance sheet shows:', ['Assets and liabilities', 'Only sales', 'Only staff', 'Only tax rates'], 0),
            ('Which is an asset?', ['Cash in the bank', 'A loan you owe', 'Unpaid rent', 'A tax bill'], 0),
            ('GST is a:', ['Tax on goods and services', 'Type of loan', 'Bank account', 'Insurance plan'], 0),
            ('Saving means:', ['Keeping money for later', 'Spending it all', 'Borrowing', 'Gifting only'], 0)],
        'advanced': [
            ('Debit and credit entries in double-entry bookkeeping must:', ['Balance', 'Be equal to tax', 'Be negative', 'Be deleted monthly'], 0),
            ('A mutual fund pools money from many investors to:', ['Invest in a mix of securities', 'Lend only to friends', 'Pay taxes', 'Print currency'], 0),
            ('Depreciation is:', ['Fall in the value of an asset over time', 'A type of profit', 'A bank fee', 'A tax refund'], 0),
            ('Working capital equals:', ['Current assets minus current liabilities', 'Total assets', 'Net profit', 'Equity plus debt'], 0),
            ('Which ratio shows ability to pay short-term debts?', ['Current ratio', 'Tax ratio', 'Age ratio', 'Growth ratio'], 0)],
    },
    'design': {
        'basic': [
            ('Which colours are primary in the RYB model?', ['Red, yellow, blue', 'Green, orange, pink', 'Black, white, grey', 'Brown, purple, teal'], 0),
            ('What does UI stand for?', ['User Interface', 'Universal Internet', 'Unique Idea', 'Update Info'], 0),
            ('White space in a design helps with:', ['Readability', 'Making files bigger', 'Adding ads', 'Hiding text'], 0),
            ('Which file type keeps a transparent background?', ['PNG', 'JPG', 'MP3', 'TXT'], 0),
            ('A logo should be:', ['Simple and memorable', 'As complex as possible', 'Always black', 'Hidden'], 0)],
        'advanced': [
            ('Which principle helps the eye find the most important item first?', ['Visual hierarchy', 'File compression', 'Random colour', 'Mirror image'], 0),
            ('UX research methods include:', ['User interviews and usability tests', 'Only colour picking', 'Only coding', 'Only printing'], 0),
            ('A wireframe is:', ['A low-detail layout of a screen', 'A final photo', 'A video file', 'A tax form'], 0),
            ('Good contrast between text and background improves:', ['Accessibility', 'Download size', 'Server speed', 'Battery only'], 0),
            ('Vector graphics stay sharp because they are:', ['Made of shapes and paths', 'Made of pixels', 'Photos', 'Scanned'], 0)],
    },
}

# Pass mark for every quiz: share of correct answers
PASS_FRACTION = 0.6
