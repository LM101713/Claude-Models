// Fictional league data: all teams, cities and names are invented for this game.
(function () {
  const PG = (window.PG = window.PG || {});

  const D = (PG.Data = {});

  D.LEAGUE = 'POCKET GRIDIRON LEAGUE';
  D.FINAL_NAME = 'GOLDEN GRIDIRON';
  D.CONFS = ['SUMMIT', 'COASTAL'];
  D.DIVS = ['NORTH', 'SOUTH', 'EAST', 'WEST'];

  // 24-colour team palette (also offered in the team creator).
  D.PALETTE = [
    '#c8102e', '#e8504a', '#f28c28', '#ffb81c', '#ffd23f', '#9bc53d',
    '#2e8b57', '#1d6b44', '#1aa7a7', '#4fc3f7', '#2f6fde', '#1d3c8f',
    '#14224e', '#5b2a86', '#9b59d0', '#d6519b', '#7a1f2b', '#8b5a2b',
    '#c8a165', '#a7a9ac', '#5a5f66', '#22252b', '#f4f0e6', '#0b6e4f',
  ];

  // [city, nickname, abbr, primary, secondary]; 8 divisions of 4 (conf, div) in order.
  D.TEAMS = [
    // SUMMIT NORTH
    ['Ironhaven', 'Forgemen', 'IRH', '#5a5f66', '#ffb81c'],
    ['Pinecrest', 'Lumberjacks', 'PIN', '#1d6b44', '#f4f0e6'],
    ['Frostport', 'Yetis', 'FRP', '#4fc3f7', '#14224e'],
    ['Granite Falls', 'Rams', 'GRF', '#7a1f2b', '#c8a165'],
    // SUMMIT SOUTH
    ['Sun Mesa', 'Scorpions', 'SMS', '#f28c28', '#22252b'],
    ['Red Canyon', 'Raptors', 'RCN', '#c8102e', '#ffd23f'],
    ['Dustwater', 'Drifters', 'DST', '#c8a165', '#7a1f2b'],
    ['Bayou Point', 'Gators', 'BYP', '#2e8b57', '#f28c28'],
    // SUMMIT EAST
    ['Harbor City', 'Mariners', 'HBC', '#1d3c8f', '#a7a9ac'],
    ['Kingsbridge', 'Royals', 'KGB', '#5b2a86', '#ffd23f'],
    ['Old Mill', 'Millers', 'OML', '#8b5a2b', '#f4f0e6'],
    ['Liberty Bay', 'Patriots', 'LBB', '#14224e', '#c8102e'],
    // SUMMIT WEST
    ['Silver Peak', 'Miners', 'SVP', '#a7a9ac', '#1d3c8f'],
    ['Thunder Ridge', 'Bison', 'THR', '#22252b', '#e8504a'],
    ['Copper Creek', 'Coyotes', 'CPC', '#c8a165', '#1aa7a7'],
    ['High Plains', 'Stallions', 'HPL', '#7a1f2b', '#f4f0e6'],
    // COASTAL NORTH
    ['Stormhaven', 'Krakens', 'STH', '#0b6e4f', '#9bc53d'],
    ['Northgate', 'Wolves', 'NGT', '#5a5f66', '#4fc3f7'],
    ['Glacier Bay', 'Polars', 'GLB', '#f4f0e6', '#2f6fde'],
    ['Ashford', 'Hawks', 'ASH', '#22252b', '#ffb81c'],
    // COASTAL SOUTH
    ['Palm Harbor', 'Flamingos', 'PLM', '#d6519b', '#1aa7a7'],
    ['Coral Keys', 'Barracudas', 'CRK', '#1aa7a7', '#f28c28'],
    ['Magnolia', 'Hornets', 'MAG', '#ffd23f', '#22252b'],
    ['Delta City', 'Blues', 'DTC', '#2f6fde', '#f4f0e6'],
    // COASTAL EAST
    ['Brightwater', 'Admirals', 'BRW', '#14224e', '#ffd23f'],
    ['Foxhollow', 'Foxes', 'FXH', '#e8504a', '#f4f0e6'],
    ['Steel Harbor', 'Titans', 'STL', '#22252b', '#a7a9ac'],
    ['Emerald Isle', 'Shamrocks', 'EMI', '#2e8b57', '#ffd23f'],
    // COASTAL WEST
    ['Neon City', 'Voltage', 'NEO', '#9b59d0', '#9bc53d'],
    ['Redwood', 'Grizzlies', 'RDW', '#8b5a2b', '#2e8b57'],
    ['Solano', 'Suns', 'SOL', '#ffb81c', '#c8102e'],
    ['Twin Rivers', 'Otters', 'TWR', '#1d3c8f', '#f28c28'],
  ];

  D.FIRST = [
    'Aaron', 'Abe', 'Adrian', 'Alec', 'Alonzo', 'Amari', 'Andre', 'Ansel', 'Arlo', 'Armand', 'Austin', 'Avery',
    'Barrett', 'Beau', 'Ben', 'Blake', 'Bo', 'Boyd', 'Brady', 'Brent', 'Brock', 'Bryce', 'Byron', 'Cade',
    'Cal', 'Calvin', 'Carl', 'Carson', 'Cedric', 'Chase', 'Cole', 'Colby', 'Corey', 'Cruz', 'Curtis', 'Dale',
    'Damon', 'Dante', 'Darius', 'Dax', 'Deacon', 'Dean', 'Dempsey', 'Derek', 'Desmond', 'Dev', 'Dion', 'Dom',
    'Drew', 'Duke', 'Dwayne', 'Eli', 'Elijah', 'Emmett', 'Enzo', 'Ezra', 'Felix', 'Finn', 'Flynn', 'Gabe',
    'Gage', 'Gavin', 'Grady', 'Grant', 'Gus', 'Hank', 'Hayes', 'Hector', 'Hollis', 'Hugo', 'Ike', 'Isaiah',
    'Jace', 'Jalen', 'Jamal', 'Jarvis', 'Jasper', 'Jax', 'Jerome', 'Joel', 'Jonah', 'Jordy', 'Jude', 'Julius',
    'Kade', 'Kai', 'Keon', 'Knox', 'Kyler', 'Lamar', 'Lance', 'Leon', 'Levi', 'Logan', 'Luca', 'Luke',
    'Malik', 'Marco', 'Marcus', 'Mason', 'Matteo', 'Miles', 'Monty', 'Moses', 'Nate', 'Nico', 'Noel', 'Omar',
    'Otis', 'Owen', 'Pablo', 'Pierce', 'Quinn', 'Rafe', 'Ray', 'Reed', 'Reggie', 'Rex', 'Rhett', 'Rico',
    'Rocco', 'Roman', 'Rory', 'Ross', 'Rudy', 'Ryder', 'Sal', 'Sam', 'Santi', 'Saul', 'Seth', 'Shane',
    'Silas', 'Sonny', 'Stellan', 'Tate', 'Teddy', 'Theo', 'Tito', 'Toby', 'Trey', 'Troy', 'Tucker', 'Ty',
    'Victor', 'Vince', 'Wade', 'Walker', 'Wes', 'Wiley', 'Xavier', 'Yusuf', 'Zane', 'Zeke',
  ];

  D.LAST = [
    'Abbott', 'Acosta', 'Adair', 'Alder', 'Ames', 'Archer', 'Ashby', 'Baker', 'Baldwin', 'Banks', 'Barlow', 'Barnes',
    'Baxter', 'Beckett', 'Bell', 'Benson', 'Bishop', 'Blackwood', 'Bolton', 'Booker', 'Bowman', 'Boyle', 'Bradford', 'Brennan',
    'Briggs', 'Brooks', 'Burke', 'Caldwell', 'Calloway', 'Carver', 'Castillo', 'Chandler', 'Clay', 'Coleman', 'Conley', 'Cooper',
    'Cortez', 'Crane', 'Crawford', 'Cross', 'Dalton', 'Daniels', 'Darby', 'Dawson', 'Delgado', 'Dixon', 'Doyle', 'Drake',
    'Duffy', 'Dunn', 'Easton', 'Ellis', 'Emerson', 'Espinoza', 'Farley', 'Fenton', 'Ferris', 'Fields', 'Fisher', 'Fleming',
    'Ford', 'Foster', 'Fowler', 'Franco', 'Gaines', 'Garner', 'Garrett', 'Gentry', 'Gibbs', 'Gill', 'Goodwin', 'Graves',
    'Greer', 'Griffin', 'Hale', 'Hardy', 'Harlan', 'Hawkins', 'Hayward', 'Hendrix', 'Hicks', 'Holloway', 'Hooper', 'Horton',
    'Hudson', 'Ingram', 'Irving', 'Jarrett', 'Jennings', 'Kane', 'Keller', 'Kemp', 'Kendrick', 'Kirby', 'Knight', 'Lambert',
    'Lane', 'Larkin', 'Lawson', 'Lindqvist', 'Lowe', 'Lucero', 'Lyons', 'Mack', 'Maddox', 'Malone', 'Marsh', 'Mathis',
    'Maxwell', 'McCall', 'Mercer', 'Merritt', 'Monroe', 'Moody', 'Moreno', 'Nash', 'Navarro', 'Nolan', 'Norris', 'Novak',
    'Oakley', 'Odom', 'Okafor', 'Oliver', 'Orr', 'Osborne', 'Pace', 'Palmer', 'Parish', 'Payne', 'Pena', 'Pike',
    'Porter', 'Pratt', 'Quincy', 'Ramsey', 'Randall', 'Reeves', 'Reyes', 'Rhodes', 'Rios', 'Roach', 'Rollins', 'Rowe',
    'Russo', 'Salazar', 'Sawyer', 'Shaw', 'Shepherd', 'Sims', 'Slater', 'Sloan', 'Snyder', 'Sparks', 'Stafford', 'Stark',
    'Stone', 'Strickland', 'Sutton', 'Tanner', 'Tate', 'Thorne', 'Tolbert', 'Travis', 'Tucker', 'Underwood', 'Vance', 'Vaughn',
    'Voss', 'Wagner', 'Walsh', 'Ward', 'Warner', 'Watts', 'Weaver', 'Webb', 'Whitaker', 'Wilder', 'Winslow', 'Wolfe',
    'Wood', 'Wyatt', 'Yates', 'York', 'Young', 'Zamora', 'Zeller',
  ];

  D.COLLEGES = [
    'North Plains St', 'Coastal Tech', 'Riverbend U', 'Mountain A&M', 'Lakeshore St', 'Desert Valley',
    'Eastfield U', 'Westbrook College', 'Southern Pines', 'Capital City U', 'Prairie State', 'Bayside U',
    'Highland Tech', 'Central Union', 'Redstone St', 'Timberline U', 'Gulf Coast St', 'Northern Lights',
    'Oak Valley', 'Twin Peaks U', 'Sandhill St', 'Iron Range U', 'Clearwater', 'Harbor State',
  ];

  D.COACH_FIRST = ['Bill', 'Dan', 'Gene', 'Hal', 'Jim', 'Lou', 'Mike', 'Pete', 'Ron', 'Sid', 'Ted', 'Walt',
    'Ann', 'Bea', 'Dot', 'Jo', 'Kay', 'Liz', 'Mae', 'Pat', 'Sue', 'Val', 'Ray', 'Art'];

  D.INJURIES = [
    ['SPRAINED ANKLE', 1, 3], ['HAMSTRING', 1, 4], ['BRUISED RIBS', 1, 2], ['CONCUSSION', 1, 3],
    ['SHOULDER STRAIN', 2, 4], ['KNEE SPRAIN', 2, 6], ['HIGH ANKLE SPRAIN', 3, 6], ['BROKEN HAND', 3, 6],
    ['TORN MCL', 5, 9], ['BROKEN LEG', 8, 14], ['TORN ACL', 12, 20],
  ];
})();
