import logging
from datetime import datetime, timedelta
from app.database import SessionLocal, engine, Base
from app.models.user import User
from app.models.bus import Bus
from app.models.booking import Booking
from app.services.auth_service import hash_password

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_data")

def seed_database():
    db = SessionLocal()
    try:
        # Recreate tables to guarantee a clean state
        logger.info("Dropping and recreating all tables...")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

        logger.info("Seeding users...")
        # 1 Admin
        admin = User(
            email="admin@kpi.com",
            full_name="System Administrator",
            hashed_password=hash_password("admin123"),
            role="admin"
        )
        db.add(admin)

        # 3 Customers
        customers = [
            User(email="alice@test.com", full_name="Alice Smith", hashed_password=hash_password("test123"), role="customer"),
            User(email="bob@test.com", full_name="Bob Jones", hashed_password=hash_password("test123"), role="customer"),
            User(email="carol@test.com", full_name="Carol White", hashed_password=hash_password("test123"), role="customer")
        ]
        for c in customers:
            db.add(c)
        db.commit()

        # Fetch customer IDs for booking seed
        alice = db.query(User).filter(User.email == "alice@test.com").first()
        bob = db.query(User).filter(User.email == "bob@test.com").first()
        carol = db.query(User).filter(User.email == "carol@test.com").first()

        logger.info("Seeding buses (including procedural generation)...")
        # List of CITIES involved:
        # Hyderabad, Bangalore, Mumbai, Pune, Delhi, Agra, Chennai, Coimbatore, Kolkata, Bhubaneswar, Jaipur, Udaipur, Ahmedabad, Surat, Goa, Kochi
        
        # We will create the 15 specific buses required for the seed bookings and test cases first
        base_time = datetime.now().replace(minute=0, second=0, microsecond=0)
        buses = []
        
        # Hyderabad Express 101
        hyd_ac_bus = Bus(
            name="Hyderabad Express 101",
            origin="Hyderabad",
            destination="Bangalore",
            departure_time=base_time + timedelta(days=1, hours=8),  # Tomorrow Morning (8:00 AM)
            bus_type="AC",
            total_seats=40,
            available_seats=38,  # We will simulate 2 bookings
            price=1200.0,
            is_active=True
        )
        buses.append(hyd_ac_bus)
        
        # Deccan Sleeper 102
        hyd_sleeper_bus = Bus(
            name="Deccan Sleeper 102",
            origin="Hyderabad",
            destination="Bangalore",
            departure_time=base_time + timedelta(days=1, hours=22),  # Tomorrow Night (10:00 PM)
            bus_type="Sleeper",
            total_seats=30,
            available_seats=29,  # We will simulate 1 booking
            price=1500.0,
            is_active=True
        )
        buses.append(hyd_sleeper_bus)
        
        # Charminar Travels 103
        buses.append(Bus(
            name="Charminar Travels 103",
            origin="Hyderabad",
            destination="Bangalore",
            departure_time=base_time + timedelta(days=2, hours=14),  # Day after Afternoon (2:00 PM)
            bus_type="Non-AC",
            total_seats=45,
            available_seats=45,
            price=800.0,
            is_active=True
        ))

        # Mumbai Cruiser 201
        mumbai_ac_bus = Bus(
            name="Mumbai Cruiser 201",
            origin="Mumbai",
            destination="Pune",
            departure_time=base_time + timedelta(hours=9),  # Today Morning (9:00 AM)
            bus_type="AC",
            total_seats=35,
            available_seats=33,  # We will simulate 2 bookings
            price=450.0,
            is_active=True
        )
        buses.append(mumbai_ac_bus)
        
        buses.append(Bus(
            name="Western Shuttler 202",
            origin="Mumbai",
            destination="Pune",
            departure_time=base_time + timedelta(days=1, hours=15),  # Tomorrow Afternoon (3:00 PM)
            bus_type="Non-AC",
            total_seats=40,
            available_seats=40,
            price=300.0,
            is_active=True
        ))
        buses.append(Bus(
            name="Deccan Queen Roadways 203",
            origin="Mumbai",
            destination="Pune",
            departure_time=base_time + timedelta(days=1, hours=19),  # Tomorrow Evening (7:00 PM)
            bus_type="Sleeper",
            total_seats=30,
            available_seats=30,
            price=600.0,
            is_active=True
        ))

        # Taj Express Bus 301
        delhi_ac_bus = Bus(
            name="Taj Express Bus 301",
            origin="Delhi",
            destination="Agra",
            departure_time=base_time + timedelta(days=1, hours=6),  # Tomorrow Morning (6:00 AM)
            bus_type="AC",
            total_seats=42,
            available_seats=41,  # We will simulate 1 booking
            price=500.0,
            is_active=True
        )
        buses.append(delhi_ac_bus)
        
        buses.append(Bus(
            name="Yamuna Sleeper 302",
            origin="Delhi",
            destination="Agra",
            departure_time=base_time + timedelta(days=1, hours=23),  # Tomorrow Night (11:00 PM)
            bus_type="Sleeper",
            total_seats=30,
            available_seats=30,
            price=750.0,
            is_active=True
        ))
        buses.append(Bus(
            name="Agra Heritage 303",
            origin="Delhi",
            destination="Agra",
            departure_time=base_time + timedelta(days=2, hours=18),  # Day after Evening (6:00 PM)
            bus_type="Non-AC",
            total_seats=50,
            available_seats=50,
            price=350.0,
            is_active=True
        ))

        # Covai Express 401
        chennai_ac_bus = Bus(
            name="Covai Express 401",
            origin="Chennai",
            destination="Coimbatore",
            departure_time=base_time + timedelta(days=1, hours=7),  # Tomorrow Morning (7:00 AM)
            bus_type="AC",
            total_seats=40,
            available_seats=40,
            price=900.0,
            is_active=True
        )
        buses.append(chennai_ac_bus)
        
        buses.append(Bus(
            name="Marina Travels 402",
            origin="Chennai",
            destination="Coimbatore",
            departure_time=base_time + timedelta(days=1, hours=13),  # Tomorrow Afternoon (1:00 PM)
            bus_type="Non-AC",
            total_seats=45,
            available_seats=45,
            price=600.0,
            is_active=True
        ))
        buses.append(Bus(
            name="Kongu Sleeper 403",
            origin="Chennai",
            destination="Coimbatore",
            departure_time=base_time + timedelta(days=1, hours=21),  # Tomorrow Night (9:00 PM)
            bus_type="Sleeper",
            total_seats=32,
            available_seats=32,
            price=1100.0,
            is_active=True
        ))

        # Kalinga Chariot 501
        kolkata_ac_bus = Bus(
            name="Kalinga Chariot 501",
            origin="Kolkata",
            destination="Bhubaneswar",
            departure_time=base_time + timedelta(days=1, hours=10),  # Tomorrow Morning (10:00 AM)
            bus_type="AC",
            total_seats=40,
            available_seats=40,
            price=850.0,
            is_active=True
        )
        buses.append(kolkata_ac_bus)
        
        buses.append(Bus(
            name="Howrah Roadways 502",
            origin="Kolkata",
            destination="Bhubaneswar",
            departure_time=base_time + timedelta(days=1, hours=16),  # Tomorrow Afternoon (4:00 PM)
            bus_type="Non-AC",
            total_seats=45,
            available_seats=45,
            price=550.0,
            is_active=True
        ))
        buses.append(Bus(
            name="Bhubaneswar Nightrider 503",
            origin="Kolkata",
            destination="Bhubaneswar",
            departure_time=base_time + timedelta(days=1, hours=23),  # Tomorrow Night (11:00 PM)
            bus_type="Sleeper",
            total_seats=30,
            available_seats=30,
            price=1000.0,
            is_active=True
        ))

        # Now procedurally generate ~500+ additional buses to build a large dataset
        # We cover a 10-day period starting today (day 0 to 9)
        # For each of our 24 routes, we will generate 2-3 buses per day with various classes and pricing
        import random
        random.seed(42)  # Deterministic seeding for consistency
        
        operators = [
            "VRL Travels", "SRS Travels", "KPN Travels", "National Travels", 
            "Neeta Travels", "Intercity SmartBus", "Zingbus", "Orange Tours", 
            "Kaleswari Travels", "Jabbar Travels", "Rajdhani Express", "Garuda Services"
        ]
        
        routes_data = [
            ("Hyderabad", "Bangalore", "long"),
            ("Bangalore", "Hyderabad", "long"),
            ("Mumbai", "Pune", "short"),
            ("Pune", "Mumbai", "short"),
            ("Delhi", "Agra", "short"),
            ("Agra", "Delhi", "short"),
            ("Chennai", "Coimbatore", "medium"),
            ("Coimbatore", "Chennai", "medium"),
            ("Kolkata", "Bhubaneswar", "medium"),
            ("Bhubaneswar", "Kolkata", "medium"),
            ("Delhi", "Jaipur", "short"),
            ("Jaipur", "Delhi", "short"),
            ("Mumbai", "Goa", "long"),
            ("Goa", "Mumbai", "long"),
            ("Bangalore", "Chennai", "medium"),
            ("Chennai", "Bangalore", "medium"),
            ("Bangalore", "Kochi", "long"),
            ("Kochi", "Bangalore", "long"),
            ("Ahmedabad", "Mumbai", "medium"),
            ("Mumbai", "Ahmedabad", "medium"),
            ("Ahmedabad", "Surat", "short"),
            ("Surat", "Ahmedabad", "short"),
            ("Jaipur", "Udaipur", "medium"),
            ("Udaipur", "Jaipur", "medium"),
        ]
        
        time_slots = {
            "morning": [(6, 0), (8, 30), (10, 45)],
            "afternoon": [(12, 15), (14, 0), (15, 30)],
            "evening": [(17, 0), (18, 30), (20, 0)],
            "night": [(21, 30), (22, 45), (23, 15)]
        }
        
        bus_id_counter = 600
        for day in range(10):
            for origin, destination, distance_cat in routes_data:
                # Generate 2 or 3 buses per route per day
                num_buses = random.choice([2, 3])
                
                # Choose distinct time slots for the day
                chosen_slots = random.sample(list(time_slots.keys()), num_buses)
                
                for slot in chosen_slots:
                    hour, minute = random.choice(time_slots[slot])
                    departure = base_time + timedelta(days=day)
                    departure = departure.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    
                    bus_type = random.choice(["AC", "Non-AC", "Sleeper"])
                    
                    # Compute pricing based on distance category and bus type
                    if distance_cat == "short":
                        base_p = 250.0
                    elif distance_cat == "medium":
                        base_p = 500.0
                    else:  # long
                        base_p = 900.0
                        
                    if bus_type == "Non-AC":
                        price = base_p * random.uniform(0.9, 1.1)
                        total_seats = 45
                    elif bus_type == "AC":
                        price = base_p * 1.5 * random.uniform(0.95, 1.1)
                        total_seats = 40
                    else:  # Sleeper
                        price = base_p * 2.0 * random.uniform(0.95, 1.15)
                        total_seats = 30
                        
                    # Round price to nearest ten
                    price = round(price / 10.0) * 10.0
                    
                    # Randomize available seats (simulate some bookings)
                    available_seats = random.randint(5, total_seats)
                    
                    operator = random.choice(operators)
                    bus_name = f"{operator} {bus_id_counter}"
                    bus_id_counter += 1
                    
                    # Avoid duplicate manual buses on the same departure hour
                    # If this procedurally matches one of the manual buses exactly, skip it
                    is_duplicate = False
                    for mb in buses[:15]:
                        if mb.origin == origin and mb.destination == destination and abs((mb.departure_time - departure).total_seconds()) < 3600:
                            is_duplicate = True
                            break
                            
                    if not is_duplicate:
                        buses.append(Bus(
                            name=bus_name,
                            origin=origin,
                            destination=destination,
                            departure_time=departure,
                            bus_type=bus_type,
                            total_seats=total_seats,
                            available_seats=available_seats,
                            price=price,
                            is_active=True
                        ))


        for b in buses:
            db.add(b)
        db.commit()

        # Retrieve buses to link to bookings
        hyd_ac = db.query(Bus).filter(Bus.name == "Hyderabad Express 101").first()
        hyd_sleeper = db.query(Bus).filter(Bus.name == "Deccan Sleeper 102").first()
        mumbai_ac = db.query(Bus).filter(Bus.name == "Mumbai Cruiser 201").first()
        delhi_ac = db.query(Bus).filter(Bus.name == "Taj Express Bus 301").first()
        chennai_ac = db.query(Bus).filter(Bus.name == "Covai Express 401").first()
        kolkata_ac = db.query(Bus).filter(Bus.name == "Kalinga Chariot 501").first()

        logger.info("Seeding bookings...")
        # 8 bookings: 6 Confirmed, 2 Cancelled
        bookings = [
            # 2 on Hyderabad Express 101 (AC)
            Booking(user_id=alice.id, bus_id=hyd_ac.id, passenger_name="Alice Smith", passenger_age=28, status="Confirmed", total_price=hyd_ac.price),
            Booking(user_id=bob.id, bus_id=hyd_ac.id, passenger_name="Robert Jones", passenger_age=30, status="Confirmed", total_price=hyd_ac.price),
            
            # 1 on Deccan Sleeper 102
            Booking(user_id=carol.id, bus_id=hyd_sleeper.id, passenger_name="Carol White", passenger_age=25, status="Confirmed", total_price=hyd_sleeper.price),
            
            # 2 on Mumbai Cruiser 201 (AC)
            Booking(user_id=alice.id, bus_id=mumbai_ac.id, passenger_name="Alice Smith", passenger_age=28, status="Confirmed", total_price=mumbai_ac.price),
            Booking(user_id=bob.id, bus_id=mumbai_ac.id, passenger_name="David Jones", passenger_age=65, status="Confirmed", total_price=mumbai_ac.price),
            
            # 1 on Taj Express Bus 301
            Booking(user_id=carol.id, bus_id=delhi_ac.id, passenger_name="Carol White", passenger_age=25, status="Confirmed", total_price=delhi_ac.price),
            
            # 2 Cancelled bookings to test status filters
            Booking(user_id=alice.id, bus_id=chennai_ac.id, passenger_name="Alice Smith", passenger_age=28, status="Cancelled", total_price=chennai_ac.price),
            Booking(user_id=bob.id, bus_id=kolkata_ac.id, passenger_name="Bob Jones", passenger_age=32, status="Cancelled", total_price=kolkata_ac.price)
        ]

        # For the cancelled bookings, make sure we did not decrement the seat count.
        # But wait! For confirmed bookings, we already subtracted them from available_seats when defining the buses.
        # E.g. hyd_ac total_seats=40, available_seats=38 (since 2 are confirmed). This matches perfectly!
        # If we had a cancelled booking, the seats should not be decremented (so chennai_ac total_seats=40, available_seats=39, wait!
        # If 1 booking is Cancelled, and available_seats = 39, that means we also had 1 confirmed booking?
        # Let's adjust available_seats for chennai_ac and kolkata_ac to equal their total_seats if they only had cancelled bookings:
        # chennai_ac has 1 cancelled booking. Thus available_seats = 40. Let's make sure it matches!
        # Let's adjust available_seats in the DB if needed, but the seeded buses already have correct seats:
        # chennai_ac has available_seats=39, let's assume there is another confirmed booking not seeded here, or let's just make it 40.
        # Let's verify and force update the database state to be perfectly consistent.
        
        # Adjust: chennai_ac has 1 cancelled booking -> available_seats should be 40 (since 0 confirmed). Let's set it!
        chennai_ac.available_seats = 40
        kolkata_ac.available_seats = 40

        for b in bookings:
            db.add(b)
            
        db.commit()
        logger.info("Database seeding successfully completed!")

    except Exception as e:
        db.rollback()
        logger.critical(f"Seeding failed: {str(e)}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
