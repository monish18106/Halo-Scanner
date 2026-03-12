from flask import Blueprint,render_template
from models.invoice import collection
from bson.objectid import ObjectId

dashboard_routes=Blueprint("dashboard_routes",__name__)

@dashboard_routes.route("/")
def dashboard():

    invoices=list(collection.find().sort("_id",-1))

    return render_template("dashboard.html",invoices=invoices)


@dashboard_routes.route("/invoice/<id>")
def view_invoice(id):

    invoice=collection.find_one({"_id":ObjectId(id)})

    return render_template("invoice_view.html",invoice=invoice)