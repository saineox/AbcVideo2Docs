    
    def _smart_screenshot_capture(self):
        """Capture screenshots when screen content changes (smart mode)"""
        self.logger.info("📸 Smart screenshot capture thread started")
        
        last_capture_time = 0
        min_interval = 5  # Minimum 5 seconds between screenshots
        
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            
            while self.recording:
                if self.paused:
                    time.sleep(0.5)
                    continue
                
                current_time = time.time()
                
                # Check if enough time has passed
                if current_time - last_capture_time < min_interval:
                    time.sleep(1)
                    continue
                
                try:
                    # Capture current screen
                    screenshot = sct.grab(monitor)
                    img = Image.frombytes('RGB', screenshot.size, screenshot.rgb)
                    
                    # Calculate perceptual hash
                    current_hash = imagehash.phash(img)
                    
                    # Check if screen content changed significantly
                    if self.last_screenshot_hash is None:
                        # First screenshot
                        should_capture = True
                        self.logger.info("📸 Capturing initial screenshot")
                    else:
                        # Compare with last screenshot
                        hash_diff = current_hash - self.last_screenshot_hash
                        should_capture = hash_diff > 5  # Threshold for change detection
                        
                        if should_capture:
                            self.logger.info(f"📸 Screen change detected (diff: {hash_diff})")
                    
                    if should_capture:
                        # Save screenshot
                        timestamp = datetime.now().strftime("%H%M%S")
                        screenshot_path = os.path.join(
                            self.screenshots_dir,
                            f"screenshot_{self.screenshot_count:04d}_{timestamp}.png"
                        )
                        
                        img.save(screenshot_path)
                        self.screenshot_count += 1
                        self.last_screenshot_hash = current_hash
                        last_capture_time = current_time
                        
                        # Log and queue progress
                        self.logger.info(f"✅ Screenshot #{self.screenshot_count} saved: {screenshot_path}")
                        self.progress_queue.put({
                            "type": "screenshot",
                            "count": self.screenshot_count,
                            "path": screenshot_path
                        })
                
                except Exception as e:
                    self.logger.error(f"Screenshot capture error: {e}")
                
                # Check interval
                time.sleep(2)
        
        self.logger.info(f"📸 Screenshot capture ended. Total: {self.screenshot_count}")
