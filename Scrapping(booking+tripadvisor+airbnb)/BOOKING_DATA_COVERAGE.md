# Booking.com Data Coverage

This project now tries to collect all useful Booking.com data that is reasonably exposed during scraping.

## Can Be Collected From Booking.com

### Stays / Accommodations

- Hotel or property ID
- Property name
- Accommodation type
- Property URL
- Address
- City
- Country code
- Latitude and longitude
- Display location
- Distance from city center
- Beach distance and beach walking time
- Nearby beach names
- Central location flag
- Review score
- Review count
- Review score text
- Star rating
- Description and summary
- Main photo
- Additional visible gallery images from the property page
- Property badges
- Facilities visible in search results and property pages
- Meal plan
- Free cancellation flag
- No prepayment flag
- Pet-related flag where exposed
- Sustainability flag and certifications where exposed
- Price and currency for the searched date
- Availability or sold-out status
- Check-in and check-out time when visible
- Child, pet, payment, and house-rule policy text when visible

### Hotel Reviews

- Unique review ID, or a generated stable ID when Booking does not expose one
- Reviewer name
- Reviewer country
- Review score
- Review title
- Positive review text
- Negative review text
- General review text
- Review date
- Stayed or visit date
- Room name/type
- Review language
- Hotel response text when exposed
- Hotel response date when exposed

### Attractions / Activities

- Product or attraction ID
- Name
- Description and short description
- Product URL
- Address
- City
- Country
- Latitude and longitude
- Review score and review count
- Primary and gallery images
- Price and currency
- Bookable/availability status
- Available-from date or schedule where exposed
- Category, type, and tags
- Duration
- Free cancellation flag
- Cancellation policy
- Guided tour flag
- Family-friendly indicator
- Badges, flags, highlights, and visible features
- Supplier or operator information when exposed

### Historical Observations

- Daily price observations
- Availability observations
- Check-in date
- Check-out date
- Scraped timestamp

## Not Available Or Not Reliable From Booking.com

The following should not be expected from Booking.com alone:

- Restaurant listings as a complete restaurant database
- Bar, club, cafe, or nightlife listings as a complete category
- Restaurant reviews
- Full attraction review text for every attraction
- Google Maps business data such as opening hours, phone numbers, websites, popular times, and Google Place IDs
- Complete room-by-room price inventory for every hotel room type
- Guaranteed full image gallery for every hotel, because some images load lazily or behind scripts
- Guaranteed hotel management response data for every review
- Exact official business license information for every place
- Live availability beyond what Booking exposes for the searched dates
- Data hidden behind login, verification, A/B testing, region restrictions, or anti-bot protection

For restaurants, bars, cafes, nightlife, opening hours, phone numbers, and broader local-business coverage, the project should add another source such as Google Maps or Tripadvisor.
