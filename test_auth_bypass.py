#!/usr/bin/env python3
"""
Test script to verify JWT authentication bypass works correctly in dev mode.
"""

import sys
import os
sys.path.append('.')

def test_dev_mode():
    """Test development mode authentication bypass."""
    print("=== Testing Development Mode (ENV=dev) ===")
    
    # Set environment variable for this test
    os.environ['ENV'] = 'dev'
    
    # Import after setting ENV
    from app.main import app
    from app.core.config import settings
    from app.api import deps
    
    print(f"ENV setting: {settings.ENV}")
    print(f"Dependency overrides count: {len(app.dependency_overrides)}")
    
    assert settings.ENV == "dev", "ENV should be 'dev'"
    assert len(app.dependency_overrides) == 1, "Should have 1 dependency override"
    assert deps.get_current_user in app.dependency_overrides, "Should override get_current_user"
    
    # Test the override function
    override_func = app.dependency_overrides[deps.get_current_user]
    user = override_func()
    
    assert user is not None, "Should return a user"
    assert user.email == "dev@example.com", "Should return dev user"
    assert user.role.value == "admin", "Should have admin role"
    
    print(f"✅ Dev user: {user.name} ({user.email}) - Role: {user.role}")
    print("✅ Development mode test passed!")

def test_prod_mode():
    """Test production mode - no authentication bypass."""
    print("\n=== Testing Production Mode (ENV=prod) ===")
    
    # Set environment variable for this test
    os.environ['ENV'] = 'prod'
    
    # Clear the imported modules to force reload
    modules_to_clear = [m for m in sys.modules.keys() if m.startswith('app.')]
    for module in modules_to_clear:
        del sys.modules[module]
    
    # Import after setting ENV
    from app.main import app
    from app.core.config import settings
    
    print(f"ENV setting: {settings.ENV}")
    print(f"Dependency overrides count: {len(app.dependency_overrides)}")
    
    assert settings.ENV == "prod", "ENV should be 'prod'"
    assert len(app.dependency_overrides) == 0, "Should have no dependency overrides"
    
    print("✅ Production mode test passed!")

def test_existing_user_scenario():
    """Test that existing user is returned instead of creating dev user."""
    print("\n=== Testing Existing User Scenario ===")
    
    # Set environment variable for this test
    os.environ['ENV'] = 'dev'
    
    # Clear the imported modules to force reload
    modules_to_clear = [m for m in sys.modules.keys() if m.startswith('app.')]
    for module in modules_to_clear:
        del sys.modules[module]
    
    from sqlalchemy.orm import Session
    from app.db.session import SessionLocal
    from app.db import models
    from app.core.security import get_password_hash
    from app.main import app
    from app.api import deps
    
    # Create a test user first
    db: Session = SessionLocal()
    try:
        # Clear existing users
        db.query(models.User).delete()
        db.commit()
        
        # Create a test user
        test_user = models.User(
            name="Test User",
            email="test@example.com", 
            hashed_password=get_password_hash("test123"),
            role=models.Role.employee,
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
        
        print(f"Created test user: {test_user.name} ({test_user.email})")
        
        # Now test the override function
        override_func = app.dependency_overrides[deps.get_current_user]
        returned_user = override_func()
        
        assert returned_user.id == test_user.id, "Should return the existing user"
        assert returned_user.email == "test@example.com", "Should return the test user, not dev user"
        
        print(f"✅ Returned user: {returned_user.name} ({returned_user.email})")
        print("✅ Existing user scenario test passed!")
        
    finally:
        db.close()

if __name__ == "__main__":
    try:
        test_dev_mode()
        test_prod_mode() 
        test_existing_user_scenario()
        print("\n🎉 All tests passed! JWT authentication bypass is working correctly.")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
