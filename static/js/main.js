document.addEventListener("DOMContentLoaded", function(){

    const form = document.getElementById("uploadForm");

    if(form){

        form.addEventListener("submit", function(){

            const btn = document.getElementById("uploadBtn");

            btn.innerText = "Processing...";

            btn.disabled = true;

        });

    }

});