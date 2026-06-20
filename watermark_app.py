import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, ttk, Label, Button
from PIL import Image, ImageTk



class WatermarkApp:
    def __init__(self, root):
        self.root = root
        root.title("Watermark Embedder, Recoverer and Tampering Tool")

        self.carrier_img = None
        self.secret_img = None
        self.watermarked_img = None
        self.tampered_img = None

        #Setup GUI Menu
        menu = ttk.Notebook(root)
        self.embed_button = ttk.Frame(menu)
        self.recover_button = ttk.Frame(menu)
        self.detect_button = ttk.Frame(menu)
        self.create_button = ttk.Frame(menu)
        menu.add(self.embed_button, text="Embedding Watermark")
        menu.add(self.recover_button, text="Recover Watermark")
        menu.add(self.detect_button, text="Detect Tampering")
        menu.add(self.create_button, text="Create Watermark")
        menu.pack(expand = 1, fill="both")

        self.setup_embed_button()
        self.setup_recover_button()
        self.setup_detect_button()
        self.setup_wm_button()
#------------------------------------------------------------------------------------------------------------------------
    def setup_embed_button(self):
        #Embedding Watermark Buttons
        Button(self.embed_button, text="Upload Carrier Image", command=self.load_carrier_img).pack()
        Button(self.embed_button, text="Upload Secret Image", command=self.load_secret_img).pack()
        Button(self.embed_button, text="Apply Watermark", command=self.apply_watermark).pack()
        Button(self.embed_button, text="Save Image", command=self.save_img).pack()
        self.embed_status = Label(self.embed_button, text ="")
        self.embed_status.pack()
    
    def load_carrier_img(self):
        path = filedialog.askopenfilename()
        if path:
            self.carrier_img = cv2.imread(path)
            self.embed_status.config(text="Carrier Image Uploaded")
    
    def load_secret_img(self):
        path = filedialog.askopenfilename()
        if path:
            self.secret_img = cv2.imread(path)
            self.embed_status.config(text="Secret Image Uploaded")
    
    def apply_watermark(self):
        if self.carrier_img is None or self.secret_img is None:
            self.embed_status.config(text="Load both secret and carrier images")
            return
        
        #Convert carrier for easier sift point detection
        grey_carrier_img = cv2.cvtColor(self.carrier_img, cv2.COLOR_BGR2GRAY)

        #Convert secret for easier implanting
        grey_secret_img = cv2. cvtColor(self.secret_img, cv2.COLOR_BGR2GRAY)
        binarised_secret_img = 1 - (grey_secret_img // 255)

        #Create sift object thank you cv2 and find keypoints in carrier
        sift = cv2.SIFT_create()
        keypoints = sift.detect(grey_carrier_img, None)

        #Loop over kps of carrier and implant binarised secret image
        for kp in keypoints:
            x, y = int(kp.pt[0]), int(kp.pt[1])
    
            #Since watermark is just square for now, just find its half size
            half_watermark = int(binarised_secret_img.shape[0] //2)

            #Defining start coords, top left
            x_start_point = x - half_watermark
            y_start_point = y - half_watermark

            #Check Bounds
            if (0 <= x_start_point < grey_carrier_img.shape[1] - binarised_secret_img.shape[1]) and \
            (0 <= y_start_point < grey_carrier_img.shape[0] - binarised_secret_img.shape[0]):
        
                #Create patch to apply watermark if bounds are valid
                patch = grey_carrier_img[y_start_point : y_start_point + binarised_secret_img.shape[0], 
                x_start_point : x_start_point + binarised_secret_img.shape[1]]
        
                #Simple adding watermark using lsb
                patch &= 0b11111110
                patch |= binarised_secret_img.astype(np.uint8)

                #Only greyscale so far so just clip to 255 if we go above
                np.clip(patch,0,255,out = patch)
        
        self.watermarked_img = grey_carrier_img
        self.embed_status.config(text="Watermark Applied")
    
    def save_img(self):
        if self.watermarked_img is not None:
            path = filedialog.asksaveasfilename(defaultextension=".png")
            if path: 
                cv2.imwrite(path,self.watermarked_img)
                self.embed_status.config(text="Saved Image")


#------------------------------------------------------------------------------------------------------------------------
    def setup_recover_button(self):
        #Recovering Watermark Buttons
        Button(self.recover_button, text="Upload Watermarked Image", command=self.load_watermarked_image).pack()
        Button(self.recover_button, text="Upload suspected watermark", command=self.load_watermark_pattern).pack()
        Button(self.recover_button, text="Recover Watermark", command=self.recover_watermark).pack()
        self.recover_status = Label(self.recover_button, text= "")
        self.recover_status.pack()
        self.recover_patch = tk.Text(self.recover_button, height = 10, width = 60)
        self.recover_patch.pack()

    def load_watermarked_image(self):
        path = filedialog.askopenfilename()
        if path:
            self.watermarked_img = cv2.imread(path)
            self.recover_status.config(text="Image Uploaded")
    
    def load_watermark_pattern(self):
        path = filedialog.askopenfilename()
        if path:
            self.secret_img = cv2.imread(path)
            self.recover_status.config(text="Secret Image Uploaded")

    def recover_watermark(self):
        if self.watermarked_img is None or self.secret_img is None:
            self.recover_status.config(text="Image not uploaded")
            return

        #Similar to applying, convert to grey, run sift
        grey_watermarked_image = cv2.cvtColor(self.watermarked_img, cv2.COLOR_BGR2GRAY)
        sift = cv2.SIFT_create()
        keypoints = sift.detect(grey_watermarked_image, None)

        #Expected Pattern of input image
        watermark = cv2.cvtColor(self.secret_img, cv2.COLOR_BGR2GRAY)
        watermark = 1 - (watermark // 255)
        
        patch_size = watermark.shape[0]
        half = patch_size // 2

        self.recover_patch.delete('1.0', tk.END)
        
        #Loop through sift keypoints, find patch within kp and check against uploaded pattern
        for kp in keypoints:
            x, y = int(kp.pt[0]), int(kp.pt[1])
            x_start = x - half
            y_start = y - half

            if (0 <= x_start < grey_watermarked_image.shape[1] - patch_size) and \
            (0 <= y_start < grey_watermarked_image.shape[0] - patch_size):
            
                patch = grey_watermarked_image[y_start:y_start+patch_size, x_start:x_start+patch_size]
                extracted_wm = patch & 1

                #Check for a match 
                if np.array_equal(extracted_wm, watermark):
                    pattern = "\n".join([" ".join(map(str, row)) for row in extracted_wm])
                    self.recover_patch.insert(tk.END, f"Watermark found at: ({x}, {y}):\n{pattern}\n\n")
                    self.recover_status.config(text="Image contains watermark")
                    return
        
        self.recover_status.config(text="No watermark detected")
#------------------------------------------------------------------------------------------------------------------------
    def setup_detect_button(self):
        #Detecting Tampering Buttons
        Button(self.detect_button, text="Upload Tampered Image", command=self.load_tampered_image).pack()
        Button(self.detect_button, text="Upload Suspected Pattern", command=self.load_watermark_pattern).pack()
        Button(self.detect_button, text="Detect Tampering", command=self.detect_tampering).pack()
        self.detect_status = Label(self.detect_button, text= "")
        self.detect_status.pack()
        self.detect_patch = tk.Text(self.detect_button, height = 10, width = 60)
        self.detect_patch.pack()

    def load_tampered_image(self):
        path = filedialog.askopenfilename()
        if path:
            self.tampered_img = cv2.imread(path)
            self.detect_status.config(text="Image Uploaded")

    def detect_tampering(self):
        grey_tampered_image = cv2.cvtColor(self.tampered_img, cv2.COLOR_BGR2GRAY)
        sift = cv2.SIFT_create()
        keypoints = sift.detect(grey_tampered_image, None)

        #Expected Pattern of input image
        watermark = cv2.cvtColor(self.secret_img, cv2.COLOR_BGR2GRAY)
        watermark = 1 - (watermark // 255)
        
        patch_size = watermark.shape[0]
        half = patch_size // 2
        vanished_kps = []
        total = 0

        self.detect_patch.delete('1.0', tk.END)
        
        for kp in keypoints:
            x, y = int(kp.pt[0]), int(kp.pt[1])
            x_start = x - half
            y_start = y - half

            if (0 <= x_start < grey_tampered_image.shape[1] - patch_size) and \
            (0 <= y_start < grey_tampered_image.shape[0] - patch_size):
            
                patch = grey_tampered_image[y_start:y_start+patch_size, x_start:x_start+patch_size]
                extracted_wm = patch & 1
                total +=1

                #Find kps and check all the positions where the expected watermark should be
                if not np.array_equal(extracted_wm, watermark):
                    
                    pattern = "\n".join([" ".join(map(str, row)) for row in extracted_wm])
                    self.detect_patch.insert(tk.END, f"Watermark not present at: ({x}, {y}):\n{pattern}\n\n")
                    vanished_kps.append(kp)
                    
        missing = len(vanished_kps)
        self.detect_status.config(text=f"{missing} / {total} keypoints detected where watermarked pattern matched")

        if missing / total > 0.3:
            self.detect_status.config(text = "\n The image is likely tampered")
        else:
            self.detect_status.config(text = "\n It is unlikely that the image is tampered")
        
        #When i upload the original non watermarked image, it tells me the number of points where the watermark is NOT present.
        #But when i upload the watermarked image, it tells me the number of points where the watermark is NOT present
        #Therefore, comparing the watermark ver and the original should show that the watermark ver is not present in a significantly lower number of points compared to original.

        if vanished_kps:
            kp_image = cv2.drawKeypoints(self.tampered_img, vanished_kps, None, flags= cv2.DRAW_MATCHES_FLAGS_DRAW_RICH_KEYPOINTS)
            cv2.imshow("KP visualised", kp_image)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
#------------------------------------------------------------------------------------------------------------------------
    def setup_wm_button(self):
        self.buttons = []
        self.watermark_shape = np.zeros((3,3), dtype=np.uint8)

        #Make grid for user to input watermark
        for i in range(3):
            row = []
            for j in range(3):
                pixel = Button(self.create_button, width = 5, height = 3, bg='white', command = lambda i=i, j=j:
                               self.choose_pixel(i,j))
                pixel.grid(row=i, column = j, padx = 3, pady=3)
                row.append(pixel)
            self.buttons.append(row)
        
         #Save button
        Button(self.create_button, text="Download Watermark", command = self.save_watermark).grid(row=4, column=0, columnspan=3, pady=10)
        self.save_status = Label(self.create_button, text="")
        self.save_status.grid(row=5, column=0, columnspan=3)
    
    #Called whenever user clicks button (grid position)
    def choose_pixel(self, i , j):
        self.watermark_shape[i,j] ^=1
        color = 'black' if self.watermark_shape[i,j] else 'white'
        self.buttons[i][j].configure(bg=color)
    
    def save_watermark(self):
        path = filedialog.asksaveasfilename(defaultextension=".png")
        if path:
            img = ((1 -self.watermark_shape) * 255).astype(np.uint8)
            cv2.imwrite(path, img)
            self.save_status.config(text="Watermark Downloaded")
#------------------------------------------------------------------------------------------------------------------------
root = tk.Tk()
wm_app = WatermarkApp(root)
root.mainloop()