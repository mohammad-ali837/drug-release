from flask import Flask, render_template, request, send_file
import numpy as np
import io
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
import base64
from fpdf import FPDF

app = Flask(__name__)

param_ranges = {
    "D": (1e-12, 1e-9),
    "ε": (0.2, 0.5),
    "τ": (1.4, 10),
    "A": (0.01, 0.40),
    "Cs": (0.05, 0.40),
    "t": (0, 24)
}

def calc_Q(D, eps, tau, A, Cs, t):
    val = (D * eps / tau) * (2 * A - eps * Cs) * Cs * t
    return np.sqrt(val) if val > 0 else 0

@app.route("/", methods=["GET", "POST"])
def index():
    values = {k: (v[0]+v[1])/2 for k, v in param_ranges.items()}
    plots = {}

    if request.method == "POST":
        for p in param_ranges.keys():
            try:
                val = float(request.form.get(p))
                min_val, max_val = param_ranges[p]
                if val < min_val or val > max_val:
                    val = (min_val + max_val) / 2
                values[p] = val
            except:
                pass

        for p in param_ranges.keys():
            fig = plt.figure(figsize=(5, 3))
            ax = fig.add_subplot(111)
            x_vals = np.linspace(param_ranges[p][0], param_ranges[p][1], 100)
            y_vals = []
            for x in x_vals:
                temp = values.copy()
                temp[p] = x
                y_vals.append(calc_Q(temp["D"], temp["ε"], temp["τ"], temp["A"], temp["Cs"], temp["t"]))
            ax.plot(x_vals, y_vals, color='#006699')
            ax.set_xlabel(p, fontsize=12)
            ax.set_ylabel('Q', fontsize=12)
            ax.grid(True, linestyle='--', alpha=0.7)
            fig.tight_layout()

            png_image = io.BytesIO()
            FigureCanvas(fig).print_png(png_image)
            plots[p] = base64.b64encode(png_image.getvalue()).decode('utf-8')
            plt.close(fig)

    return render_template("index.html", values=values, param_ranges=param_ranges, plots=plots)

@app.route("/download_pdf", methods=["POST"])
def download_pdf():
    values = {k: float(request.form.get(k)) for k in param_ranges.keys()}
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    for p in param_ranges.keys():
        fig = plt.figure(figsize=(6, 4))
        ax = fig.add_subplot(111)
        x_vals = np.linspace(param_ranges[p][0], param_ranges[p][1], 100)
        y_vals = []
        for x in x_vals:
            temp = values.copy()
            temp[p] = x
            y_vals.append(calc_Q(temp["D"], temp["ε"], temp["τ"], temp["A"], temp["Cs"], temp["t"]))
        ax.plot(x_vals, y_vals, color='#006699')
        ax.set_xlabel(p, fontsize=14)
        ax.set_ylabel('Q', fontsize=14)
        ax.grid(True, linestyle='--', alpha=0.7)
        fig.tight_layout()

        img_data = io.BytesIO()
        FigureCanvas(fig).print_png(img_data)
        img_data.seek(0)

        img_path = f"{p}.png"
        with open(img_path, "wb") as f:
            f.write(img_data.getvalue())

        pdf.add_page()
        pdf.set_font("Arial", size=16)
        pdf.cell(0, 10, f"Q vs {p}", ln=True, align='C')
        pdf.image(img_path, x=15, y=25, w=180)
        plt.close(fig)

    pdf_output = io.BytesIO()
    pdf.output(pdf_output)
    pdf_output.seek(0)

    return send_file(pdf_output, as_attachment=True, download_name="Q_graphs.pdf", mimetype="application/pdf")

if __name__ == "__main__":
    app.run(debug=True)