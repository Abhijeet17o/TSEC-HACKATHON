"""
Data seeding script for SentimentScope with Supabase
Populates the database with synthetic social media data.
"""

import os
import sys
from datetime import datetime
from sqlalchemy.exc import IntegrityError

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.database import SessionLocal, engine, create_tables
from database.models import Base, Post
from synthetic_data_generator import SyntheticDataGenerator


class DataSeeder:
    """Manages seeding synthetic data into the database."""
    
    def __init__(self):
        self.generator = SyntheticDataGenerator()
        
    def create_database_schema(self):
        """Create all database tables."""
        print("Creating database tables...")
        try:
            Base.metadata.create_all(bind=engine)
            print("✅ Database tables created successfully")
        except Exception as e:
            print(f"❌ Error creating tables: {e}")
            raise
    
    def seed_posts(self, count: int = 1000, batch_size: int = 100):
        """Seed synthetic posts into the database."""
        print(f"Generating {count} synthetic posts...")
        
        db = SessionLocal()
        total_inserted = 0
        
        try:
            # Generate posts in batches to avoid memory issues
            for i in range(0, count, batch_size):
                batch_count = min(batch_size, count - i)
                print(f"Processing batch {i//batch_size + 1}/{(count + batch_size - 1)//batch_size}...")
                
                # Generate batch of synthetic posts
                synthetic_posts = self.generator.generate_batch(batch_count)
                
                # Convert to database models
                db_posts = []
                for post_data in synthetic_posts:
                    # Convert datetime strings to datetime objects
                    if isinstance(post_data.get('timestamp'), str):
                        post_data['timestamp'] = datetime.fromisoformat(post_data['timestamp'])
                    if isinstance(post_data.get('published_at'), str):
                        post_data['published_at'] = datetime.fromisoformat(post_data['published_at'])
                    
                    # Create Post model instance
                    db_post = Post(**post_data)
                    db_posts.append(db_post)
                
                # Insert batch into database
                try:
                    db.add_all(db_posts)
                    db.commit()
                    total_inserted += len(db_posts)
                    print(f"✅ Inserted {len(db_posts)} posts (Total: {total_inserted})")
                
                except IntegrityError as e:
                    db.rollback()
                    print(f"⚠️ Integrity error in batch, trying individual inserts: {e}")
                    
                    # Try inserting individually to skip duplicates
                    for post in db_posts:
                        try:
                            db.add(post)
                            db.commit()
                            total_inserted += 1
                        except IntegrityError:
                            db.rollback()
                            # Skip duplicate post_id
                            continue
                
                except Exception as e:
                    db.rollback()
                    print(f"❌ Error inserting batch: {e}")
                    continue
            
            print(f"✅ Data seeding completed! Total posts inserted: {total_inserted}")
            
        except Exception as e:
            print(f"❌ Error during seeding: {e}")
            raise
        finally:
            db.close()
    
    def seed_sample_data_by_category(self):
        """Seed sample data with specific distributions for testing."""
        print("Seeding sample data by category...")
        
        db = SessionLocal()
        
        try:
            # Define specific test scenarios
            scenarios = [
                {"platform": "Twitter", "sentiment": "Positive", "market_segment": "Technology", "count": 50},
                {"platform": "Twitter", "sentiment": "Negative", "market_segment": "Technology", "count": 30},
                {"platform": "Instagram", "sentiment": "Positive", "market_segment": "Fashion & Retail", "count": 40},
                {"platform": "YouTube", "sentiment": "Neutral", "market_segment": "Entertainment", "count": 25},
                {"platform": "Reddit", "sentiment": "Negative", "market_segment": "Finance", "count": 20},
                {"platform": "Ads", "sentiment": "Positive", "market_segment": "Automotive", "count": 15}
            ]
            
            total_inserted = 0
            
            for scenario in scenarios:
                count = scenario.pop("count")
                print(f"Generating {count} posts for {scenario}...")
                
                posts_data = self.generator.generate_batch(count, **scenario)
                
                for post_data in posts_data:
                    # Convert datetime strings
                    if isinstance(post_data.get('timestamp'), str):
                        post_data['timestamp'] = datetime.fromisoformat(post_data['timestamp'])
                    if isinstance(post_data.get('published_at'), str):
                        post_data['published_at'] = datetime.fromisoformat(post_data['published_at'])
                    
                    try:
                        db_post = Post(**post_data)
                        db.add(db_post)
                        db.commit()
                        total_inserted += 1
                    except IntegrityError:
                        db.rollback()
                        continue
                    except Exception as e:
                        db.rollback()
                        print(f"Error inserting post: {e}")
                        continue
            
            print(f"✅ Sample data seeding completed! Total posts: {total_inserted}")
            
        except Exception as e:
            print(f"❌ Error during sample seeding: {e}")
            raise
        finally:
            db.close()
    
    def clear_all_data(self):
        """Clear all existing data from the database."""
        print("Clearing all existing data...")
        
        db = SessionLocal()
        try:
            deleted_count = db.query(Post).count()
            db.query(Post).delete()
            db.commit()
            print(f"✅ Cleared {deleted_count} posts from database")
        except Exception as e:
            db.rollback()
            print(f"❌ Error clearing data: {e}")
            raise
        finally:
            db.close()
    
    def get_data_summary(self):
        """Get summary of current data in the database."""
        print("Database Summary:")
        print("-" * 40)
        
        db = SessionLocal()
        try:
            total_posts = db.query(Post).count()
            print(f"Total Posts: {total_posts}")
            
            if total_posts > 0:
                # Platform distribution
                platform_counts = db.query(Post.platform, db.func.count(Post.id)).group_by(Post.platform).all()
                print("\nPlatform Distribution:")
                for platform, count in platform_counts:
                    print(f"  {platform}: {count}")
                
                # Sentiment distribution
                sentiment_counts = db.query(Post.sentiment_polarity, db.func.count(Post.id)).group_by(Post.sentiment_polarity).all()
                print("\nSentiment Distribution:")
                for sentiment, count in sentiment_counts:
                    print(f"  {sentiment}: {count}")
                
                # Market segment distribution
                segment_counts = db.query(Post.market_segment, db.func.count(Post.id)).group_by(Post.market_segment).all()
                print("\nMarket Segment Distribution:")
                for segment, count in segment_counts:
                    if segment:  # Skip null values
                        print(f"  {segment}: {count}")
        
        except Exception as e:
            print(f"❌ Error getting summary: {e}")
        finally:
            db.close()


def main():
    """Main function to run the data seeding process."""
    seeder = DataSeeder()
    
    print("🚀 SentimentScope Data Seeder")
    print("=" * 50)
    
    # Check command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "clear":
            seeder.clear_all_data()
            return
        elif command == "summary":
            seeder.get_data_summary()
            return
        elif command == "sample":
            seeder.create_database_schema()
            seeder.seed_sample_data_by_category()
            seeder.get_data_summary()
            return
    
    try:
        # Create database schema
        seeder.create_database_schema()
        
        # Seed with synthetic data
        post_count = 1000
        if len(sys.argv) > 1:
            try:
                post_count = int(sys.argv[1])
            except ValueError:
                print("Invalid post count, using default 1000")
        
        seeder.seed_posts(count=post_count)
        
        # Show summary
        seeder.get_data_summary()
        
        print("\n🎉 Data seeding completed successfully!")
        print(f"Your Supabase database now contains {post_count} synthetic social media posts")
        print("Ready for sentiment analysis and forecasting!")
        
    except Exception as e:
        print(f"\n💥 Data seeding failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()