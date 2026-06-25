// Navbar Color Change

window.addEventListener("scroll",()=>{

let nav=document.querySelector(".navbar");

if(window.scrollY>80){

nav.style.background="#111";

nav.style.padding="10px 0";

}else{

nav.style.background="rgba(0,0,0,.45)";

nav.style.padding="15px 0";

}

});

// Smooth Scroll

document.querySelectorAll('a[href^="#"]').forEach(anchor=>{

anchor.addEventListener("click",function(e){

e.preventDefault();

document.querySelector(this.getAttribute("href")).scrollIntoView({

behavior:"smooth"

});

});

});