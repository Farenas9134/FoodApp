// @ts-ignore
import "../../css/navbar.css";
// @ts-ignore
import logo from "../../assets/icons/ReciKeep-logo.svg";
// @ts-ignore
import profile from "../../assets/icons/profile.svg";
import { Link } from 'react-router-dom';
import { api } from '../api';
import { useState } from 'react';
import { useAuth } from '../../pages/Auth';
 
function NavBar(){

    const {user, loading, logout} = useAuth();

    if (user) {
         return (
        <nav className="nav">
            <Link to="/">
                <img src={logo} 
                alt="Site logo" 
                className="site-logo w-auto h-auto min-w-[150px] min-h-[40px] object-contain"/>
            </Link>
            <ul>
                <li><Link to="/recipes">Recipes</Link></li>
                {/* <li><Link to="/community">Community</Link></li> */}
                <li><Link to="/pantry">Pantry</Link></li>
                <li><Link to="/saved-recipes">My Recipes</Link></li>
                <li><Link to="/about">About Us</Link></li>
                <li><Link to="/contact">Contact</Link></li>
            </ul>
            <ul>
                {/* Link to profile page will replace */}
                <Link to="/profile"> 
                    <img src={profile}
                    alt="Profile logo"
                    width="50"
                    height="50"/>
                </Link>
            </ul>
        </nav>
    );
    } else {
         return (
        <nav className="nav">
            <Link to="/">
                <img src={logo} 
                alt="Site logo" 
                className="site-logo w-auto h-auto min-w-[150px] min-h-[40px] object-contain"/>
            </Link>
            <ul>
                <li><Link to="/recipes">Recipes</Link></li>
                {/* <li><Link to="/community">Community</Link></li> */}
                <li><Link to="/pantry">Pantry</Link></li>
                <li><Link to="/about">About Us</Link></li>
                <li><Link to="/contact">Contact</Link></li>
            </ul>
            <ul>
                {/* Removed sign up link from navbar, will instead link to it from the login page */}
                <Link to="/login" className="login">Log In</Link>
            </ul>
        </nav>
    );
    }
}

export default NavBar